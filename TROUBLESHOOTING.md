# 🔧 故障排除指南

## 🚀 快速启动（3步搞定）

```bash
# 1. 给脚本加权限
chmod +x "一键启动.sh"

# 2. 直接运行
./"一键启动.sh"

# 3. 浏览器访问 http://127.0.0.1:8000
```

---

## ❌ 常见问题 & 解决方案

### 问题 1：打开浏览器显示 "前端未构建"

**原因**：`npm run build` 失败，前端文件没有生成。

**解决方案**：

```bash
cd frontend

# 方法1：跳过类型检查直接构建
npx vite build

# 方法2：如果还是失败，清理后重试
rm -rf node_modules package-lock.json
npm install --registry https://registry.npmmirror.com
npx vite build

# 验证
ls -la ../backend/app/static/
# 应该看到 assets/ 和 index.html
```

**Node.js 版本问题说明**：
- Node.js 24.x 与 `vue-tsc@1.x` 有兼容性问题
- 用 `npx vite build` 跳过类型检查，不影响功能
- 或者降级到 Node.js 20.x LTS

---

### 问题 2：SyntaxError: f-string: unmatched ')'

**原因**：`logs.py` 第 39 行 f-string 引号冲突 bug。

**解决方案**：

```bash
# 脚本已经会自动修复，也可以手动改
nano backend/app/modules/logs.py
```

找到第 39 行，把：
```python
        result.errors.append(f"{desc + "存在")
```

改成：
```python
                result.errors.append(f"{desc} 日志文件存在")
```

---

### 问题 3：访问页面 404 Not Found

**原因**：静态文件路径配置问题。

**解决方案**：

```bash
# 确认文件位置
ls -la backend/app/static/

# 如果没有，手动复制
cp -r frontend/dist/* backend/app/static/

# 重启服务
./"一键启动.sh"
```

---

### 问题 4：端口被占用

```bash
# 查看占用 8000 端口的进程
sudo lsof -i :8000

# 杀掉进程
sudo kill -9 <PID>

# 或者换端口
export LINUX_ER_PORT=8080
sudo python3 -m uvicorn backend.app.main:app --port 8080
```

---

### 问题 5：npm install 很慢 / 失败

使用国内镜像加速：

```bash
# 临时使用镜像
npm install --registry https://registry.npmmirror.com

# 永久设置镜像
npm config set registry https://registry.npmmirror.com
```

---

### 问题 6：某些模块扫描报错

**原因**：权限不足或者命令不存在。

**解决方案**：

```bash
# 确保用 sudo 运行
sudo ./"一键启动.sh"

# 单独测试某个模块
python3 -c "
import sys
sys.path.insert(0, '.')
from backend.app.modules import processes
result = processes.run()
print('Status:', result.status)
print('Summary:', result.summary)
print('Errors:', result.errors)
"
```

---

### 问题 7：前端页面空白 / 加载失败

打开浏览器 F12 控制台：
- 如果是 `assets` 404，检查 `backend/app/static/assets/` 文件是否存在
- 如果是 CORS 错误，确认访问地址是 `127.0.0.1:8000` 不是 `localhost:8000`

---

## 🧪 验证步骤

### 验证后端 API

```bash
# 健康检查
curl http://127.0.0.1:8000/api/health | python3 -m json.tool

# 启动扫描
curl -X POST http://127.0.0.1:8000/api/scan/start \
  -H "Content-Type: application/json" \
  -d '{"modules": ["processes"]}'

# 查看状态
curl http://127.0.0.1:8000/api/scan/status | python3 -m json.tool
```

---

## 🔨 手动启动流程（备用方案）

如果一键脚本出问题，可以按步骤手动启动：

```bash
# ========== 第一步：修复代码 ==========
# 修复 logs.py
sed -i '/result.errors.append(f"{desc + "存在")/d' backend/app/modules/logs.py
sed -i '/existing_logs\[log_path\] = desc/a\                result.errors.append(f"{desc} 日志文件存在")' backend/app/modules/logs.py

# ========== 第二步：安装 Python 依赖 ==========
pip3 install -r requirements.txt

# ========== 第三步：构建前端 ==========
cd frontend
npm install --registry https://registry.npmmirror.com
npx vite build
cd ..

# ========== 第四步：启动服务 ==========
sudo python3 -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

---

## 📞 还不行？

1. 看终端的错误输出，通常会提示具体原因
2. 确认 Python 版本 >= 3.8
3. 确认有足够的磁盘空间
4. 检查是否有杀毒软件/防火墙拦截
