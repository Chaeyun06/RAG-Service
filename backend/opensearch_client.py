"""
OpenSearch 클라이언트 래퍼
AWS OpenSearch Service 및 자체 호스팅 OpenSearch 지원
"""

from opensearchpy import OpenSearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth
import boto3
import os
from typing import Optional, Dict
from dotenv import load_dotenv

load_dotenv()


class OpenSearchClient:
    """OpenSearch 연결 및 인덱스 관리 클라이언트"""
    
    def __init__(self):
        # OpenSearch URL (필수)
        self.opensearch_url = os.getenv("OPENSEARCH_URL")
        if not self.opensearch_url:
            raise ValueError(
                "OPENSEARCH_URL is required! "
                "Example: https://search-domain.region.es.amazonaws.com or http://localhost:9200"
            )
        
        # 플레이스홀더 검증
        if "your-" in self.opensearch_url.lower() or "example.com" in self.opensearch_url.lower():
            raise ValueError(
                f"OPENSEARCH_URL contains placeholder value: {self.opensearch_url}\n"
                "Please set a real OpenSearch URL in .env file:\n"
                "  - For local: OPENSEARCH_URL=http://localhost:9200\n"
                "  - For AWS: OPENSEARCH_URL=https://search-your-actual-domain.region.es.amazonaws.com"
            )
        
        # URL 파싱
        from urllib.parse import urlparse
        parsed_url = urlparse(self.opensearch_url)
        
        # SSL 사용 여부 (URL에서 자동 감지)
        self.use_ssl = parsed_url.scheme == "https"
        
        # 호스트와 포트 추출
        host = parsed_url.hostname
        port = parsed_url.port or (443 if self.use_ssl else 9200)
        
        print(f"🔧 Connecting to: {host}:{port} (SSL: {self.use_ssl})")
        
        # 인증 정보 가져오기
        auth = self._get_auth()
        
        # OpenSearch 클라이언트 생성
        # AWS OpenSearch의 경우 verify_certs=False로 설정 (인증서 체인 문제 방지)
        self.client = OpenSearch(
            hosts=[{'host': host, 'port': port}],
            http_auth=auth,
            use_ssl=self.use_ssl,
            verify_certs=False if self.use_ssl else True,  # HTTPS일 때 인증서 검증 비활성화
            ssl_show_warn=False,  # SSL 경고 숨김
            connection_class=RequestsHttpConnection,
            timeout=30,
            max_retries=3,
            retry_on_timeout=True,
            http_compress=True  # HTTP 압축 활성화
        )
        
        print(f"✅ OpenSearch Client initialized: {self.opensearch_url}")
        
        # 연결 테스트
        try:
            health = self.client.cluster.health()
            print(f"✅ OpenSearch Cluster Status: {health['status']}")
        except Exception as e:
            print(f"⚠️ OpenSearch connection warning: {e}")
    
    def _get_auth(self) -> Optional[tuple]:
        """인증 방식 자동 감지 (Basic Auth or AWS IAM)"""
        
        # Option 1: Basic Authentication
        username = os.getenv("OPENSEARCH_USER")
        password = os.getenv("OPENSEARCH_PASSWORD")
        
        if username and password:
            print(f"🔐 Using Basic Auth (user: {username})")
            return (username, password)
        
        # Option 2: AWS IAM Authentication
        region = os.getenv("AWS_REGION")
        if region and "amazonaws.com" in self.opensearch_url:
            print(f"🔐 Using AWS IAM Auth (region: {region})")
            try:
                credentials = boto3.Session().get_credentials()
                return AWS4Auth(
                    credentials.access_key,
                    credentials.secret_key,
                    region,
                    'es',  # service name
                    session_token=credentials.token
                )
            except Exception as e:
                print(f"⚠️ Failed to get AWS credentials: {e}")
                return None
        
        # Option 3: No Authentication (개발 환경)
        print("⚠️ No authentication configured (open access)")
        return None
    
    def create_index_if_not_exists(self, index_name: str) -> bool:
        """인덱스가 없으면 벡터 검색용 kNN 인덱스 생성
        
        Args:
            index_name: 생성할 인덱스 이름
            
        Returns:
            bool: 생성 성공 여부
        """
        try:
            # 인덱스 존재 확인
            if self.client.indices.exists(index=index_name):
                print(f"📂 Index already exists: {index_name}")
                return True
            
            # 벡터 검색을 위한 kNN 설정
            index_body = {
                "settings": {
                    "index": {
                        "knn": True,  # k-NN 활성화
                        "knn.algo_param.ef_search": 100,
                        "number_of_shards": 2,
                        "number_of_replicas": 1
                    }
                },
                "mappings": {
                    "properties": {
                        # LangChain 기본 벡터 필드명
                        "vector_field": {
                            "type": "knn_vector",
                            "dimension": 1536,
                            "method": {
                                "name": "hnsw",
                                "space_type": "l2",
                                "engine": "nmslib",
                                "parameters": {
                                    "ef_construction": 128,
                                    "m": 24
                                }
                            }
                        },
                        # 텍스트 필드
                        "text": {
                            "type": "text",
                            "analyzer": "standard"
                        },
                        # 메타데이터 필드
                        "metadata": {
                            "properties": {
                                "source": {"type": "keyword"},
                                "title": {"type": "text"},
                                "project_id": {"type": "keyword"},
                                "type": {"type": "keyword"},
                                "added_at": {"type": "date"},
                                "last_updated": {"type": "date"}
                            }
                        }
                    }
                }
            }
            
            # 인덱스 생성
            response = self.client.indices.create(index=index_name, body=index_body)
            print(f"✅ Created OpenSearch index: {index_name}")
            return response.get('acknowledged', False)
            
        except Exception as e:
            print(f"❌ Error creating index {index_name}: {e}")
            return False
    
    def delete_index(self, index_name: str) -> bool:
        """인덱스 삭제
        
        Args:
            index_name: 삭제할 인덱스 이름
            
        Returns:
            bool: 삭제 성공 여부
        """
        try:
            if self.client.indices.exists(index=index_name):
                response = self.client.indices.delete(index=index_name)
                print(f"🗑️ Deleted index: {index_name}")
                return response.get('acknowledged', False)
            else:
                print(f"⚠️ Index does not exist: {index_name}")
                return False
        except Exception as e:
            print(f"❌ Error deleting index {index_name}: {e}")
            return False
    
    def get_index_stats(self, index_name: str) -> Optional[Dict]:
        """인덱스 통계 조회
        
        Args:
            index_name: 조회할 인덱스 이름
            
        Returns:
            Dict: 인덱스 통계 정보
        """
        try:
            if not self.client.indices.exists(index=index_name):
                return None
            
            stats = self.client.indices.stats(index=index_name)
            return stats.get('indices', {}).get(index_name, {})
        except Exception as e:
            print(f"❌ Error getting stats for {index_name}: {e}")
            return None
    
    def health(self) -> Dict:
        """클러스터 헬스 체크
        
        Returns:
            Dict: 클러스터 상태 정보
        """
        try:
            return self.client.cluster.health()
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def list_indices(self, pattern: str = "*") -> list:
        """인덱스 목록 조회
        
        Args:
            pattern: 인덱스 패턴 (예: "rag-*")
            
        Returns:
            list: 인덱스 이름 리스트
        """
        try:
            indices = self.client.cat.indices(index=pattern, format='json')
            return [idx['index'] for idx in indices]
        except Exception as e:
            print(f"❌ Error listing indices: {e}")
            return []

