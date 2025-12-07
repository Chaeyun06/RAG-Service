#!/bin/bash

# 완전한 배포 패키지 생성 (소스 코드 + Docker 이미지)
# Docker Hub 없이 다른 컴퓨터로 완전히 이동 가능
# 사용법: ./create-full-package.sh [version]
# 예시: ./create-full-package.sh 1.0.0

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

VERSION=${1:-latest}
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_FILE="rag-corsor-full-${VERSION}-${TIMESTAMP}.tar.gz"
TEMP_DIR=$(mktemp -d)
PACKAGE_DIR="${TEMP_DIR}/rag-corsor"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}완전한 배포 패키지 생성${NC}"
echo -e "${GREEN}(소스 코드 + Docker 이미지)${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# 1. Docker 이미지 빌드
echo -e "${YELLOW}[1/5] Docker 이미지 빌드 중...${NC}"
./build-and-save.sh ${VERSION}

# 최신 이미지 파일 찾기
BACKEND_IMAGE=$(ls -t docker-images/rag-backend-*.tar.gz | head -1)
FRONTEND_IMAGE=$(ls -t docker-images/rag-frontend-*.tar.gz | head -1)

if [ ! -f "${BACKEND_IMAGE}" ] || [ ! -f "${FRONTEND_IMAGE}" ]; then
    echo -e "${RED}Error: 이미지 파일을 찾을 수 없습니다${NC}"
    exit 1
fi

# 2. 패키지 디렉토리 생성
echo -e "${YELLOW}[2/5] 패키지 디렉토리 준비 중...${NC}"
mkdir -p "${PACKAGE_DIR}/docker-images"

# 3. Docker 이미지 복사
echo -e "${YELLOW}[3/5] Docker 이미지 복사 중...${NC}"
cp "${BACKEND_IMAGE}" "${PACKAGE_DIR}/docker-images/"
cp "${FRONTEND_IMAGE}" "${PACKAGE_DIR}/docker-images/"

# 4. 필요한 파일들 복사
echo -e "${YELLOW}[4/5] 설정 파일 복사 중...${NC}"

# docker-compose 파일들
cp docker-compose.yml "${PACKAGE_DIR}/"
cp docker-compose.prod.yml "${PACKAGE_DIR}/" 2>/dev/null || true
cp docker-compose.dev.yml "${PACKAGE_DIR}/" 2>/dev/null || true

# 환경 설정 파일
cp .env.example "${PACKAGE_DIR}/" 2>/dev/null || true

# 문서 파일
cp README.md "${PACKAGE_DIR}/" 2>/dev/null || true
cp DOCKER_GUIDE.md "${PACKAGE_DIR}/" 2>/dev/null || true
cp DEPLOYMENT.md "${PACKAGE_DIR}/" 2>/dev/null || true

# 로드 스크립트 생성
cat > "${PACKAGE_DIR}/load-images.sh" << 'EOF'
#!/bin/bash

# Docker 이미지 로드 스크립트
# 사용법: ./load-images.sh

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Docker 이미지 로드${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

cd docker-images

# 압축 해제
echo -e "${YELLOW}[1/3] 압축 해제 중...${NC}"
for file in *.tar.gz; do
    if [ -f "$file" ]; then
        echo "  - $file"
        gunzip -f "$file"
    fi
done

# 이미지 로드
echo -e "${YELLOW}[2/3] Docker 이미지 로드 중...${NC}"
for file in *.tar; do
    if [ -f "$file" ]; then
        echo "  - $file"
        docker load -i "$file"
    fi
done

cd ..

# 확인
echo -e "${YELLOW}[3/3] 로드된 이미지 확인${NC}"
docker images | grep -E "rag-backend|rag-frontend|REPOSITORY"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ 이미지 로드 완료!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "다음 단계:"
echo -e "  1. .env 파일 생성: cp .env.example .env"
echo -e "  2. .env 파일 수정 (API 키 등 입력)"
echo -e "  3. 실행: docker-compose up -d"
echo ""
EOF

chmod +x "${PACKAGE_DIR}/load-images.sh"

# README 생성
cat > "${PACKAGE_DIR}/SETUP_GUIDE.txt" << EOF
=================================================
RAG Cursor - 완전한 배포 패키지
=================================================

이 패키지에는 다음이 포함되어 있습니다:
- Docker 이미지 파일 (Backend & Frontend)
- Docker Compose 설정
- 환경 설정 예시
- 문서

Docker Hub 없이 바로 실행할 수 있습니다!

=================================================
빠른 시작 (5분 소요)
=================================================

1. 압축 해제:
   tar -xzf rag-corsor-full-*.tar.gz
   cd rag-corsor

2. Docker 이미지 로드:
   ./load-images.sh

3. 환경 변수 설정:
   cp .env.example .env
   nano .env  # OPENAI_API_KEY 등 입력

4. 실행:
   docker-compose up -d

5. 접속:
   Frontend: http://localhost
   Backend: http://localhost:8000
   API Docs: http://localhost:8000/docs

=================================================
디렉토리 구조
=================================================

docker-images/          # Docker 이미지 파일들
  ├── rag-backend-*.tar.gz
  └── rag-frontend-*.tar.gz

docker-compose.yml      # 실행 설정
.env.example           # 환경 변수 예시
load-images.sh         # 이미지 로드 스크립트
*.md                   # 문서 파일들

=================================================
필수 요구사항
=================================================

- Docker 및 Docker Compose 설치
- 최소 2GB 여유 공간
- 인터넷 연결 (OpenSearch 이미지 다운로드용)
  * 완전히 오프라인으로 하려면 OpenSearch 이미지도 포함 필요

=================================================
상세 가이드
=================================================

자세한 내용은 다음 문서를 참조하세요:
- README.md         : 프로젝트 전체 설명
- DOCKER_GUIDE.md   : Docker 사용법
- DEPLOYMENT.md     : 배포 가이드

=================================================
문제 해결
=================================================

Q: 이미지 로드가 실패합니다
A: Docker가 실행 중인지 확인: docker info

Q: 서비스가 시작되지 않습니다
A: 로그 확인: docker-compose logs

Q: API 키 오류가 발생합니다
A: .env 파일의 OPENAI_API_KEY를 확인하세요

더 많은 정보는 DOCKER_GUIDE.md를 참조하세요.
EOF

# 5. 압축
echo -e "${YELLOW}[5/5] 최종 압축 중...${NC}"
cd "${TEMP_DIR}"
tar -czf "${OUTPUT_FILE}" rag-corsor/
cd - > /dev/null

mv "${TEMP_DIR}/${OUTPUT_FILE}" .

# 정리
rm -rf "${TEMP_DIR}"

# 파일 크기
PACKAGE_SIZE=$(du -h "${OUTPUT_FILE}" | cut -f1)

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ 완전한 배포 패키지 생성 완료!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "📦 패키지 파일: ${OUTPUT_FILE}"
echo -e "📊 크기: ${PACKAGE_SIZE}"
echo ""
echo -e "${YELLOW}포함된 내용:${NC}"
echo -e "  ✓ Backend Docker 이미지"
echo -e "  ✓ Frontend Docker 이미지"
echo -e "  ✓ Docker Compose 설정"
echo -e "  ✓ 환경 변수 예시"
echo -e "  ✓ 이미지 로드 스크립트"
echo -e "  ✓ 문서 파일들"
echo ""
echo -e "${GREEN}다른 컴퓨터에서 사용하는 방법:${NC}"
echo -e "  1. 이 파일을 다른 컴퓨터로 복사"
echo -e "  2. tar -xzf ${OUTPUT_FILE}"
echo -e "  3. cd rag-corsor"
echo -e "  4. ./load-images.sh"
echo -e "  5. cp .env.example .env && nano .env"
echo -e "  6. docker-compose up -d"
echo ""
echo -e "${YELLOW}참고: SETUP_GUIDE.txt에 자세한 설명이 있습니다${NC}"
echo ""

