from __future__ import annotations

import threading
import time
import uuid
from typing import Dict, List, Optional

from backend.app.models import Finding, ModuleResult, ScanStatus, ScanStartRequest
from backend.app.modules import ALL_MODULES


class ScannerService:
    def __init__(self):
        self.status = ScanStatus(scan_id=str(uuid.uuid4()), status="idle", modules=[])
        self._thread: Optional[threading.Thread] = None
        self._cancel_flag = False
        self._lock = threading.Lock()

    def start_scan(self, req: ScanStartRequest) -> ScanStatus:
        with self._lock:
            if self.status.status == "running":
                return self.status

            self.status = ScanStatus(
                scan_id=str(uuid.uuid4()),
                status="running",
                progress=0,
                modules=[],
            )
            self._cancel_flag = False

        selected_modules = req.modules if req.modules else [m[0] for m in ALL_MODULES]

        self._thread = threading.Thread(
            target=self._scan_worker,
            args=(selected_modules,),
            daemon=True,
        )
        self._thread.start()

        return self.status

    def _scan_worker(self, module_names: List[str]):
        total = len(module_names)
        completed = 0

        module_results: Dict[str, ModuleResult] = {}

        for module_id, module_obj in ALL_MODULES:
            if module_id not in module_names:
                continue

            if self._cancel_flag:
                break

            with self._lock:
                self.status.current_module = module_obj.DISPLAY

            try:
                result = module_obj.run()
                module_results[module_id] = result
            except Exception as e:
                module_results[module_id] = ModuleResult(
                    module=module_id,
                    display_name=module_obj.DISPLAY,
                    status="error",
                    errors=[str(e)],
                )

            completed += 1
            with self._lock:
                self.status.progress = int(completed / total * 100)
                self.status.modules = list(module_results.values())

        all_findings: List[Finding] = []
        for mr in module_results.values():
            all_findings.extend(mr.findings)

        with self._lock:
            self.status.status = "done" if not self._cancel_flag else "cancelled"
            self.status.progress = 100
            self.status.current_module = None
            self.status.modules = list(module_results.values())
            self.status.findings = all_findings

    def get_status(self) -> ScanStatus:
        with self._lock:
            return self.status.model_copy(deep=True)

    def cancel(self) -> ScanStatus:
        self._cancel_flag = True
        return self.get_status()


scanner = ScannerService()
