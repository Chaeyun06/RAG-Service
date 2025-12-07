"""
FAISS 벡터스토어를 OpenSearch로 마이그레이션하는 스크립트

기존 FAISS 인덱스의 데이터를 OpenSearch로 이전합니다.
"""

import os
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from opensearch_client import OpenSearchClient
from rag_chain import RAGChain
from dotenv import load_dotenv

load_dotenv()


def migrate_faiss_to_opensearch():
    """FAISS 벡터스토어를 OpenSearch로 마이그레이션"""
    
    print("🚀 Starting FAISS to OpenSearch migration...")
    print("=" * 60)
    
    # 임베딩 모델 초기화
    embeddings = OpenAIEmbeddings()
    
    # RAG Chain 초기화 (OpenSearch 연결)
    rag_chain = RAGChain()
    
    # OpenSearch 클라이언트
    opensearch_client = OpenSearchClient()
    
    faiss_base_path = "data/vectorstores"
    
    if not os.path.exists(faiss_base_path):
        print(f"⚠️ FAISS vectorstore directory not found: {faiss_base_path}")
        print("Nothing to migrate.")
        return
    
    # 모든 프로젝트 디렉토리 스캔
    project_dirs = [d for d in os.listdir(faiss_base_path) 
                    if os.path.isdir(os.path.join(faiss_base_path, d))]
    
    if not project_dirs:
        print("⚠️ No FAISS projects found to migrate.")
        return
    
    print(f"\n📂 Found {len(project_dirs)} FAISS project(s) to migrate:")
    for project_id in project_dirs:
        print(f"  - {project_id}")
    
    print("\n" + "=" * 60)
    
    # 각 프로젝트 마이그레이션
    success_count = 0
    fail_count = 0
    
    for project_id in project_dirs:
        print(f"\n🔄 Migrating project: {project_id}")
        print("-" * 60)
        
        project_path = os.path.join(faiss_base_path, project_id)
        
        try:
            # FAISS 인덱스 로드
            print(f"📂 Loading FAISS index from: {project_path}")
            vectorstore = FAISS.load_local(
                project_path,
                embeddings,
                allow_dangerous_deserialization=True
            )
            
            # FAISS에서 모든 문서 가져오기
            # Note: FAISS는 직접적인 문서 조회가 제한적이므로
            # docstore를 통해 접근
            print(f"📄 Extracting documents from FAISS...")
            
            # FAISS docstore에서 문서 추출
            docstore = vectorstore.docstore
            index_to_id = vectorstore.index_to_docstore_id
            
            documents = []
            for i in range(len(index_to_id)):
                doc_id = index_to_id[i]
                doc = docstore.search(doc_id)
                if doc:
                    documents.append(doc)
            
            print(f"✅ Extracted {len(documents)} documents")
            
            if len(documents) == 0:
                print(f"⚠️ No documents found in {project_id}, skipping...")
                fail_count += 1
                continue
            
            # OpenSearch 인덱스 생성
            index_name = f"rag-project-{project_id}"
            print(f"🔧 Creating OpenSearch index: {index_name}")
            opensearch_client.create_index_if_not_exists(index_name)
            
            # 프로젝트 벡터스토어 생성 및 문서 추가
            print(f"⬆️ Uploading documents to OpenSearch...")
            project_vectorstore = rag_chain.get_or_create_project_vectorstore(project_id)
            
            if project_vectorstore is None:
                print(f"❌ Failed to create OpenSearch vectorstore for {project_id}")
                fail_count += 1
                continue
            
            # 문서 배치로 추가 (한 번에 추가하면 타임아웃 가능)
            batch_size = 50
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i+batch_size]
                project_vectorstore.add_documents(batch)
                print(f"  ✓ Uploaded batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1}")
            
            print(f"✅ Successfully migrated project: {project_id}")
            success_count += 1
            
        except Exception as e:
            print(f"❌ Error migrating {project_id}: {e}")
            import traceback
            traceback.print_exc()
            fail_count += 1
    
    # 마이그레이션 결과 요약
    print("\n" + "=" * 60)
    print("📊 Migration Summary")
    print("=" * 60)
    print(f"✅ Successfully migrated: {success_count} project(s)")
    print(f"❌ Failed to migrate: {fail_count} project(s)")
    print(f"📦 Total projects: {len(project_dirs)}")
    
    if success_count == len(project_dirs):
        print("\n🎉 All projects migrated successfully!")
        print("\n💡 Next steps:")
        print("  1. Test queries on migrated projects")
        print("  2. Backup FAISS data: mv data/vectorstores data/vectorstores.backup")
        print("  3. Update deployment configuration to use OpenSearch")
    elif success_count > 0:
        print("\n⚠️ Some projects failed to migrate. Please check the errors above.")
    else:
        print("\n❌ Migration failed. Please check OpenSearch connection and try again.")


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════╗
║   FAISS to OpenSearch Migration Tool                      ║
║                                                            ║
║   This script will migrate all FAISS vectorstores to      ║
║   OpenSearch. Make sure:                                  ║
║   1. OpenSearch is running and accessible                 ║
║   2. .env file has correct OPENSEARCH_URL configured      ║
║   3. You have backed up your FAISS data                   ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    response = input("\n⚠️ Do you want to continue? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        migrate_faiss_to_opensearch()
    else:
        print("Migration cancelled.")

