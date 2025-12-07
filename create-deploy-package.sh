#!/bin/bash

# Docker 빌드에 필요한 파일들만 압축하는 스크립트
# 사용법: ./create-deploy-package.sh

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_FILE="rag-corsor-deploy-${TIMESTAMP}.tar.gz"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Docker 배포 패키지 생성${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# 임시 디렉토리 생성
TEMP_DIR=$(mktemp -d)
PROJECT_DIR="${TEMP_DIR}/rag-corsor"
mkdir -p "${PROJECT_DIR}"

echo -e "${YELLOW}필요한 파일들을 복사 중...${NC}"

# Backend 파일들 복사
echo "  - Backend 파일 복사 중..."
mkdir -p "${PROJECT_DIR}/backend"
cp -r backend/*.py "${PROJECT_DIR}/backend/" 2>/dev/null || true
cp backend/Dockerfile "${PROJECT_DIR}/backend/"
cp backend/.dockerignore "${PROJECT_DIR}/backend/"
cp backend/requirements.txt "${PROJECT_DIR}/backend/"
cp backend/pyproject.toml "${PROJECT_DIR}/backend/" 2>/dev/null || true

# Backend data 디렉토리 구조만 생성 (내용은 제외)
mkdir -p "${PROJECT_DIR}/backend/data/uploads"
mkdir -p "${PROJECT_DIR}/backend/data/vectorstores"
touch "${PROJECT_DIR}/backend/data/.gitkeep"

# Frontend 파일들 복사
echo "  - Frontend 파일 복사 중..."
mkdir -p "${PROJECT_DIR}/frontend"
cp -r frontend/src "${PROJECT_DIR}/frontend/"
cp -r frontend/public "${PROJECT_DIR}/frontend/"
cp frontend/Dockerfile "${PROJECT_DIR}/frontend/"
cp frontend/Dockerfile.dev "${PROJECT_DIR}/frontend/" 2>/dev/null || true
cp frontend/.dockerignore "${PROJECT_DIR}/frontend/"
cp frontend/package.json "${PROJECT_DIR}/frontend/"
cp frontend/package-lock.json "${PROJECT_DIR}/frontend/"
cp frontend/index.html "${PROJECT_DIR}/frontend/"
cp frontend/vite.config.ts "${PROJECT_DIR}/frontend/"
cp frontend/tsconfig.json "${PROJECT_DIR}/frontend/"
cp frontend/tsconfig.app.json "${PROJECT_DIR}/frontend/" 2>/dev/null || true
cp frontend/tsconfig.node.json "${PROJECT_DIR}/frontend/" 2>/dev/null || true
cp frontend/tailwind.config.ts "${PROJECT_DIR}/frontend/"
cp frontend/postcss.config.js "${PROJECT_DIR}/frontend/"
cp frontend/components.json "${PROJECT_DIR}/frontend/" 2>/dev/null || true
cp frontend/eslint.config.js "${PROJECT_DIR}/frontend/" 2>/dev/null || true

# 루트 레벨 파일들 복사
echo "  - 설정 파일 복사 중..."
cp build-and-push.sh "${PROJECT_DIR}/"
chmod +x "${PROJECT_DIR}/build-and-push.sh"
cp .dockerignore "${PROJECT_DIR}/" 2>/dev/null || true
cp .env.example "${PROJECT_DIR}/" 2>/dev/null || true
cp docker-compose.yml "${PROJECT_DIR}/" 2>/dev/null || true
cp docker-compose.dev.yml "${PROJECT_DIR}/" 2>/dev/null || true
cp docker-compose.prod.yml "${PROJECT_DIR}/" 2>/dev/null || true
cp Makefile "${PROJECT_DIR}/" 2>/dev/null || true
cp README.md "${PROJECT_DIR}/" 2>/dev/null || true
cp DOCKER_GUIDE.md "${PROJECT_DIR}/" 2>/dev/null || true
cp DEPLOYMENT.md "${PROJECT_DIR}/" 2>/dev/null || true

# README 파일 생성
cat > "${PROJECT_DIR}/DEPLOY_README.txt" << 'EOF'
=================================================
RAG Cursor - Docker 배포 패키지
=================================================

이 패키지에는 Docker 이미지를 빌드하고 Docker Hub에 업로드하는데
필요한 모든 파일이 포함되어 있습니다.

=================================================
빠른 시작
=================================================

1. 압축 해제:
   tar -xzf rag-corsor-deploy-YYYYMMDD_HHMMSS.tar.gz
   cd rag-corsor

2. Docker Hub에 업로드:
   ./build-and-push.sh YOUR_DOCKER_USERNAME 1.0.0

   예시:
   ./build-and-push.sh johndoe 1.0.0

3. Docker Hub 로그인이 필요합니다:
   docker login

=================================================
포함된 파일
=================================================

backend/
  - Dockerfile              : Backend 이미지 빌드 파일
  - .dockerignore          : 제외할 파일 목록
  - requirements.txt       : Python 패키지 목록
  - *.py                   : Python 소스 코드
  - data/                  : 데이터 디렉토리 (빈 폴더)

frontend/
  - Dockerfile             : Frontend 이미지 빌드 파일
  - .dockerignore         : 제외할 파일 목록
  - package.json          : Node.js 패키지 목록
  - src/                  : React 소스 코드
  - public/               : 정적 파일
  - *.ts, *.json          : 설정 파일들

루트:
  - build-and-push.sh     : 자동 빌드/업로드 스크립트
  - docker-compose*.yml   : Docker Compose 설정
  - .env.example          : 환경변수 예시
  - *.md                  : 문서 파일들

=================================================
주의사항
=================================================

- node_modules, __pycache__, .git 등은 제외되어 있습니다
- .env 파일은 보안상 제외되어 있으므로 직접 생성해야 합니다
- 실제 데이터 파일은 포함되어 있지 않습니다

=================================================
자세한 내용
=================================================

- DOCKER_GUIDE.md : Docker 사용 가이드
- DEPLOYMENT.md   : 배포 가이드
- README.md       : 프로젝트 설명

문의사항이 있으면 GitHub Issues를 이용해주세요.
EOF

echo ""
echo -e "${YELLOW}압축 파일 생성 중...${NC}"

# 압축 파일 생성
cd "${TEMP_DIR}"
tar -czf "${OUTPUT_FILE}" rag-corsor/

# 원래 디렉토리로 이동하고 파일 복사
cd - > /dev/null
mv "${TEMP_DIR}/${OUTPUT_FILE}" .

# 임시 디렉토리 정리
rm -rf "${TEMP_DIR}"

# 파일 크기 확인
FILE_SIZE=$(du -h "${OUTPUT_FILE}" | cut -f1)

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ 배포 패키지 생성 완료!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "파일명: ${OUTPUT_FILE}"
echo -e "크기: ${FILE_SIZE}"
echo ""
echo -e "다른 컴퓨터에서 사용하는 방법:"
echo -e "  1. 파일을 다른 컴퓨터로 복사"
echo -e "  2. tar -xzf ${OUTPUT_FILE}"
echo -e "  3. cd rag-corsor"
echo -e "  4. ./build-and-push.sh YOUR_DOCKER_USERNAME 1.0.0"
echo ""
echo -e "상세한 내용은 압축 해제 후 DEPLOY_README.txt를 참조하세요."
echo ""

