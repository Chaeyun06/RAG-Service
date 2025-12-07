#!/bin/bash

# Docker 이미지를 tar 파일로 저장하는 스크립트 (Docker Hub 없이)
# 사용법: ./build-and-save.sh [version]
# 예시: ./build-and-save.sh 1.0.0

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

VERSION=${1:-latest}
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="docker-images"

# 이미지 이름
BACKEND_IMAGE="rag-backend"
FRONTEND_IMAGE="rag-frontend"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Docker 이미지 빌드 및 저장${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "Version: ${VERSION}"
echo -e "Output Directory: ${OUTPUT_DIR}"
echo ""

# 출력 디렉토리 생성
mkdir -p "${OUTPUT_DIR}"

# Docker 실행 확인
echo -e "${YELLOW}Docker 실행 확인 중...${NC}"
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Error: Docker가 실행되지 않았습니다${NC}"
    exit 1
fi

# Backend 이미지 빌드
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[1/4] Backend 이미지 빌드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker build -t ${BACKEND_IMAGE}:${VERSION} -t ${BACKEND_IMAGE}:latest ./backend

# Frontend 이미지 빌드
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[2/4] Frontend 이미지 빌드 중...${NC}"
echo -e "${GREEN}========================================${NC}"
docker build -t ${FRONTEND_IMAGE}:${VERSION} -t ${FRONTEND_IMAGE}:latest ./frontend

# Backend 이미지 저장
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[3/4] Backend 이미지를 파일로 저장 중...${NC}"
echo -e "${GREEN}========================================${NC}"
BACKEND_FILE="${OUTPUT_DIR}/rag-backend-${VERSION}-${TIMESTAMP}.tar"
docker save -o "${BACKEND_FILE}" ${BACKEND_IMAGE}:${VERSION}
echo -e "${GREEN}✓ 저장됨: ${BACKEND_FILE}${NC}"

# Frontend 이미지 저장
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}[4/4] Frontend 이미지를 파일로 저장 중...${NC}"
echo -e "${GREEN}========================================${NC}"
FRONTEND_FILE="${OUTPUT_DIR}/rag-frontend-${VERSION}-${TIMESTAMP}.tar"
docker save -o "${FRONTEND_FILE}" ${FRONTEND_IMAGE}:${VERSION}
echo -e "${GREEN}✓ 저장됨: ${FRONTEND_FILE}${NC}"

# 압축
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}이미지 파일 압축 중...${NC}"
echo -e "${GREEN}========================================${NC}"
BACKEND_GZ="${BACKEND_FILE}.gz"
FRONTEND_GZ="${FRONTEND_FILE}.gz"

gzip -f "${BACKEND_FILE}"
gzip -f "${FRONTEND_FILE}"

# 파일 크기 확인
BACKEND_SIZE=$(du -h "${BACKEND_GZ}" | cut -f1)
FRONTEND_SIZE=$(du -h "${FRONTEND_GZ}" | cut -f1)

# 완료
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ 모든 이미지가 성공적으로 저장되었습니다!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "저장된 파일:"
echo -e "  📦 Backend:  ${BACKEND_GZ} (${BACKEND_SIZE})"
echo -e "  📦 Frontend: ${FRONTEND_GZ} (${FRONTEND_SIZE})"
echo ""
echo -e "${YELLOW}다른 컴퓨터에서 사용하는 방법:${NC}"
echo -e "  1. 파일들을 다른 컴퓨터로 복사"
echo -e "  2. 압축 해제:"
echo -e "     gunzip ${BACKEND_GZ##*/}"
echo -e "     gunzip ${FRONTEND_GZ##*/}"
echo -e "  3. Docker 이미지 로드:"
echo -e "     docker load -i ${BACKEND_FILE##*/}"
echo -e "     docker load -i ${FRONTEND_FILE##*/}"
echo -e "  4. 이미지 확인:"
echo -e "     docker images | grep rag"
echo -e "  5. 실행:"
echo -e "     docker-compose up -d"
echo ""
echo -e "${YELLOW}참고: docker-compose.yml도 함께 복사해야 합니다!${NC}"
echo ""

