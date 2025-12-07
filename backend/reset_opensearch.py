"""
OpenSearch 인덱스 초기화 스크립트
잘못된 인덱스를 삭제하고 올바른 구조로 재생성
"""

from opensearch_client import OpenSearchClient
import os
from dotenv import load_dotenv

load_dotenv()

def reset_opensearch_indices():
    """모든 RAG 관련 인덱스 삭제"""
    
    print("🔧 OpenSearch 인덱스 초기화 시작...")
    print("=" * 60)
    
    try:
        client = OpenSearchClient()
        
        # 모든 rag 관련 인덱스 조회
        all_indices = client.list_indices("rag-*")
        
        if not all_indices:
            print("✅ 삭제할 인덱스가 없습니다.")
            return
        
        print(f"\n📋 발견된 RAG 인덱스: {len(all_indices)}개")
        for idx in all_indices:
            print(f"  - {idx}")
        
        print("\n🗑️  인덱스 삭제 시작...")
        # 인덱스 삭제
        print("\n🗑️  인덱스 삭제 중...")
        for index_name in all_indices:
            if client.delete_index(index_name):
                print(f"  ✅ Deleted: {index_name}")
            else:
                print(f"  ❌ Failed to delete: {index_name}")
        
        print("\n" + "=" * 60)
        print("✅ 인덱스 초기화 완료!")
        print("\n다음 단계:")
        print("1. 서버를 재시작하세요: python main.py")
        print("2. 프론트엔드에서 Wiki URL을 다시 추가하세요")
        print("3. 질문을 다시 시도하세요")
        
    except Exception as e:
        print(f"❌ 에러 발생: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════╗
║   OpenSearch 인덱스 초기화 도구                           ║
║                                                            ║
║   이 스크립트는 모든 RAG 관련 인덱스를 삭제합니다.        ║
║   ⚠️  기존 데이터가 모두 삭제됩니다!                      ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    reset_opensearch_indices()

