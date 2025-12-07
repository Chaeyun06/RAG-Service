#!/bin/bash

# Docker 이미지 빌드 및 레지스트리 업로드 스크립트
# 사용법: ./build-and-push.sh [docker-username] [version]
# 예시: ./build-and-push.sh myusername 1.0.0

set -e  # 오류 발생 시 스크립트 중단

# 색상 코드
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 인자 확인
if [ -z "$1" ]; then
    echo -e "${RED}Error: Docker username이 필요합니다${NC}"
    echo "사용법: ./build-and-push.sh [docker-username] [version]"
    echo "예시: ./build-and-push.sh myusername 1.0.0"
    exit 1
fi

DOCKER_USERNAME=$1
VERSION=${2:-latest}  # 기본값 latest

# 이미지 이름 설정
BACKEND_IMAGE="${DOCKER_USERNAME}/rag-backend"
FRONTEND_IMAGE="${DOCKER_USERNAME}/rag-frontend"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Docker 이미지 빌드 및 업로드 시작${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Username: ${DOCKER_USERNAME}"
echo -e "Version: ${VERSION}"
echo -e "Backend Image: ${BACKEND_IMAGE}:${VERSION}"
echo -e "Frontend Image: ${FRONTEND_IMAGE}:${VERSION}"
echo ""

# Docker 로그인 확인
echo -e "${YELLOW}Docker에 로그인되어 있는지 확인 중...${NC}"
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Error: Docker가 실행되지 않았습니다${NC}"
    exit 1
fi

# Docker Hub 로그인 (이미 로그인되어 있으면 스킵)
echo -e "${YELLOW}Docker Hub 로그인...${NC}"
docker login || {
    echo -e "${RED}Docker 로그인 실패${NC}"
    exit 1
}

# Backend 이미지 빌드
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[1/4] Backend 이미지 빌드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker build -t ${BACKEND_IMAGE}:${VERSION} \
    -t ${BACKEND_IMAGE}:latest \
    ./backend

# Frontend 이미지 빌드
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[2/4] Frontend 이미지 빌드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker build -t ${FRONTEND_IMAGE}:${VERSION} \
    -t ${FRONTEND_IMAGE}:latest \
    ./frontend

# Backend 이미지 푸시
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[3/4] Backend 이미지 업로드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker push ${BACKEND_IMAGE}:${VERSION}
docker push ${BACKEND_IMAGE}:latest

# Frontend 이미지 푸시
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[4/4] Frontend 이미지 업로드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker push ${FRONTEND_IMAGE}:${VERSION}
docker push ${FRONTEND_IMAGE}:latest

# 완료
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ 모든 이미지가 성공적으로 업로드되었습니다!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "업로드된 이미지:"
echo -e "  - ${BACKEND_IMAGE}:${VERSION}"
echo -e "  - ${BACKEND_IMAGE}:latest"
echo -e "  - ${FRONTEND_IMAGE}:${VERSION}"
echo -e "  - ${FRONTEND_IMAGE}:latest"
echo ""
echo -e "다른 서버에서 실행하려면:"
echo -e "  1. docker-compose.yml을 복사"
echo -e "  2. .env 파일 설정"
echo -e "  3. docker-compose.yml에서 이미지 이름 변경:"
echo -e "     backend:"
echo -e "       image: ${BACKEND_IMAGE}:${VERSION}"
echo -e "     frontend:"
echo -e "       image: ${FRONTEND_IMAGE}:${VERSION}"
echo -e "  4. docker-compose up -d"
echo ""

