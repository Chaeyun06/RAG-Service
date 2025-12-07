# OpenSearch 403 에러 해결 가이드

## 🔴 현재 상황
```
AuthorizationException(403, 'User: anonymous is not authorized to perform: es:ESHttpPost')
```

- Basic Auth 설정은 되어있음 (`esadmin` 계정)
- 하지만 AWS OpenSearch가 `User: anonymous`로 인식
- 즉, **액세스 정책에서 Basic Auth를 차단하고 있음**

## 🔍 원인
AWS OpenSearch 도메인의 **액세스 정책**이 다음 중 하나로 설정되어 있을 가능성:
1. IP 기반 제한 (현재 IP가 허용 목록에 없음)
2. IAM 기반 인증만 허용
3. VPC 내부 접근만 허용
4. Fine-grained access control 설정 오류

## ✅ 해결 방법

### 방법 1: AWS Console에서 액세스 정책 수정 (권장)

1. **AWS Console 접속**
   - https://console.aws.amazon.com/aos/home?region=ap-northeast-2

2. **OpenSearch 도메인 선택**
   - 도메인: `es-boc-2212-stage-d911`

3. **Actions → Edit security configuration** 클릭

4. **Access policy 탭에서 다음 정책 적용:**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "*"
      },
      "Action": "es:*",
      "Resource": "arn:aws:es:ap-northeast-2:YOUR_ACCOUNT_ID:domain/es-boc-2212-stage-d911/*",
      "Condition": {
        "IpAddress": {
          "aws:SourceIp": [
            "59.6.84.13/32"
          ]
        }
      }
    }
  ]
}
```

**또는 IP 제한 없이 (개발 환경용):**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "*"
      },
      "Action": "es:*",
      "Resource": "arn:aws:es:ap-northeast-2:YOUR_ACCOUNT_ID:domain/es-boc-2212-stage-d911/*"
    }
  ]
}
```

5. **Save changes** 클릭

6. **5-10분 대기** (정책 적용 시간)

---

### 방법 2: Fine-grained access control 설정 확인

1. AWS Console → OpenSearch 도메인
2. **Security configuration** 탭
3. **Fine-grained access control** 섹션 확인

**Master 사용자가 `esadmin`으로 설정되어 있는지 확인:**
- Master user: `esadmin`
- Master password: 설정된 비밀번호

**만약 다르다면:**
- Edit → Master user 변경
- 또는 `.env` 파일의 `OPENSEARCH_USER`를 실제 Master user로 변경

---

### 방법 3: 임시 - Fine-grained access control 비활성화

**⚠️ 주의: 프로덕션 환경에서는 권장하지 않음**

1. AWS Console → OpenSearch 도메인
2. Actions → Edit security configuration
3. Fine-grained access control → **Disable**
4. Save changes

이렇게 하면 액세스 정책만으로 제어됨 (Basic Auth 필요 없음)

---

## 🧪 테스트 방법

정책 적용 후 테스트:

```bash
cd backend

# 테스트 1: 연결 확인
python -c "from opensearch_client import OpenSearchClient; client = OpenSearchClient(); print(client.health())"

# 테스트 2: 서버 재시작
python main.py
```

---

## 📝 현재 IP 주소
```
59.6.84.13
```

IP가 변경되면 액세스 정책도 업데이트해야 합니다.

---

## 💡 장기 해결책

### 로컬 개발용: 로컬 OpenSearch 사용
```bash
# Docker로 OpenSearch 실행
docker run -d \
  -p 9200:9200 -p 9600:9600 \
  -e "discovery.type=single-node" \
  -e "DISABLE_SECURITY_PLUGIN=true" \
  --name opensearch \
  opensearchproject/opensearch:2.11.0

# .env 파일 수정
OPENSEARCH_URL=http://localhost:9200
```

### 프로덕션용: IAM 인증 설정
```bash
# .env 파일
OPENSEARCH_URL=https://search-es-boc-2212-stage-d911-xc7on5aa2cthprxljvtyrlw7ny.ap-northeast-2.es.amazonaws.com
AWS_REGION=ap-northeast-2
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret

# OPENSEARCH_USER, OPENSEARCH_PASSWORD 주석 처리
```

---

## 🆘 여전히 안 된다면

1. **AWS 계정 담당자에게 문의**
   - OpenSearch 도메인 액세스 권한 요청
   - 현재 IP 허용 목록 추가 요청

2. **로컬 OpenSearch로 전환** (가장 빠름)
   - 위의 Docker 명령어 실행
   - `.env`의 `OPENSEARCH_URL` 변경

3. **VPN 확인**
   - 회사 VPN을 사용 중이라면 VPN IP가 허용되어 있는지 확인

