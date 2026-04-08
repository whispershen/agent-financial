#!/bin/bash

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  金融风险监控系统启动脚本${NC}"
echo -e "${BLUE}========================================${NC}"

# 检查Python虚拟环境
if [ -d "venv" ]; then
    echo -e "${GREEN}激活Python虚拟环境...${NC}"
    source venv/bin/activate
else
    echo -e "${GREEN}使用base环境...${NC}"
fi

# 检查.env文件
if [ ! -f ".env" ]; then
    echo -e "${RED}警告: .env文件不存在，创建默认配置...${NC}"
    echo "ZHIPU_API_KEY=your_api_key_here" > .env
    echo -e "${RED}请编辑.env文件填入您的智谱AI API Key${NC}"
fi

# 初始化数据库（添加示例数据）
echo -e "${GREEN}初始化数据库...${NC}"
python init_db.py

# 启动后端 (FastAPI)
echo -e "${GREEN}启动后端服务 (FastAPI)...${NC}"
cd /mnt/c/Users/wangy/financial-agent
nohup python api_server.py > api_server.log 2>&1 &
API_PID=$!
echo "后端服务 PID: $API_PID"

# 等待后端启动
sleep 3

# 检查后端是否启动成功
if ps -p $API_PID > /dev/null; then
    echo -e "${GREEN}后端服务启动成功!${NC}"
else
    echo -e "${RED}后端服务启动失败，请检查 api_server.log${NC}"
fi

# 启动前端 (Vue/Vite)
echo -e "${GREEN}启动前端服务 (Vite)...${NC}"
cd frontend
nohup npm run dev > frontend.log 2>&1 &
FRONTEND_PID=$!
echo "前端服务 PID: $FRONTEND_PID"

sleep 3

# 检查前端是否启动成功
if ps -p $FRONTEND_PID > /dev/null; then
    echo -e "${GREEN}前端服务启动成功!${NC}"
else
    echo -e "${RED}前端服务启动失败，请检查 frontend.log${NC}"
fi

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}服务已启动：${NC}"
echo -e "  后端API: ${GREEN}http://localhost:8000${NC}"
echo -e "  前端界面: ${GREEN}http://localhost:5173${NC}"
echo -e "  健康检查: ${GREEN}http://localhost:8000/api/health${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "停止服务命令: kill $API_PID $FRONTEND_PID"
echo "日志文件: api_server.log, frontend.log"
