from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import OpenSearchVectorSearch
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.schema import Document
from opensearchpy import RequestsHttpConnection
from typing import Dict, Optional, List
import os
import re
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from atlassian_client import AtlassianClient
from opensearch_client import OpenSearchClient
from slack_client import SlackClient

# 환경변수 로드 (기존 환경변수 덮어쓰기)
load_dotenv(override=True)

class RAGChain:
    def __init__(self):
        self.vectorstore = None
        self.retriever = None
        self.chain = None
        self.embeddings = None
        self.llm = None
        self.full_document = None  # 전체 문서 저장
        self.atlassian_client = AtlassianClient()  # Atlassian 클라이언트
        self.slack_client = None  # Slack 클라이언트 (필요시 초기화)
        
        # OpenSearch 클라이언트
        self.opensearch_client = OpenSearchClient()
        
        # 프로젝트별 벡터스토어 관리 (OpenSearch)
        self.project_vectorstores: Dict[str, OpenSearchVectorSearch] = {}
        
        # OpenSearch 연결 정보
        self.opensearch_url = os.getenv("OPENSEARCH_URL")
        self.opensearch_auth = self._get_opensearch_auth()
        
    def _get_opensearch_auth(self):
        """OpenSearch 인증 정보 가져오기"""
        from requests_aws4auth import AWS4Auth
        import boto3
        
        # Option 1: Basic Authentication
        username = os.getenv("OPENSEARCH_USER")
        password = os.getenv("OPENSEARCH_PASSWORD")
        
        if username and password:
            return (username, password)
        
        # Option 2: AWS IAM Authentication
        region = os.getenv("AWS_REGION")
        if region and self.opensearch_url and "amazonaws.com" in self.opensearch_url:
            try:
                credentials = boto3.Session().get_credentials()
                return AWS4Auth(
                    credentials.access_key,
                    credentials.secret_key,
                    region,
                    'es',
                    session_token=credentials.token
                )
            except Exception as e:
                print(f"⚠️ Failed to get AWS credentials: {e}")
                return None
        
        return None
        
    def initialize(self, data_path="data/inzoi_forum.txt", index_name="rag-default", force_rebuild=False):
        """RAG 체인 초기화 (OpenSearch 사용)
        
        Args:
            data_path: 데이터 파일 경로 (초기 데이터 로딩용)
            index_name: OpenSearch 인덱스 이름
            force_rebuild: True면 기존 인덱스 삭제하고 새로 생성
        """
        
        # API 키 확인
        api_key = os.getenv("OPENAI_API_KEY")
        print(f"🔍 Debug - API key from env: {api_key[:20] if api_key else 'None'}... (length: {len(api_key) if api_key else 0})")
        
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        if api_key.startswith("your-") or api_key == "your_openai_api_key_here":
            raise ValueError("OPENAI_API_KEY contains placeholder value. Please set your actual API key.")
        
        if not api_key.startswith("sk-"):
            raise ValueError(f"OPENAI_API_KEY format looks invalid (should start with 'sk-')")
        
        print(f"✅ OpenAI API Key loaded successfully (starts with: {api_key[:15]}...)")
        
        # 임베딩 모델 초기화
        self.embeddings = OpenAIEmbeddings()
        
        # OpenSearch 인덱스 생성/확인
        if force_rebuild:
            print(f"🔄 Force rebuild: deleting existing index {index_name}")
            self.opensearch_client.delete_index(index_name)
        
        self.opensearch_client.create_index_if_not_exists(index_name)
        
        # OpenSearchVectorSearch 초기화
        self.vectorstore = OpenSearchVectorSearch(
            index_name=index_name,
            embedding_function=self.embeddings,
            opensearch_url=self.opensearch_url,
            http_auth=self.opensearch_auth,
            use_ssl=self.opensearch_url.startswith("https://") if self.opensearch_url else True,
            verify_certs=True,
            connection_class=RequestsHttpConnection
            # vector_field와 text_field는 기본값 사용 (vector_field, text)
        )
        
        print(f"✅ Connected to OpenSearch index: {index_name}")
        
        # 전체 문서 내용을 메모리에 저장 (검색 후 섹션 추출용)
        if os.path.exists(data_path):
            with open(data_path, 'r', encoding='utf-8') as f:
                self.full_document = f.read()
            print(f"✅ Loaded full document from {data_path}")
        else:
            print(f"⚠️ Warning: {data_path} not found")
            self.full_document = None
        
        # 5. 검색기 생성
        self.retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": 5}  # 상위 5개 문서 검색
        )
        
        # 6. 프롬프트 생성
        prompt = PromptTemplate.from_template(
            """You are an assistant for question-answering tasks about inZOI Forum operations. 
Use the following pieces of retrieved context to answer the question. 
If you don't know the answer, just say that you don't know. 
Answer in Korean with detailed information from the context.

IMPORTANT FORMATTING RULES:
1. When you reference specific information from the context, wrap it in **bold** using Markdown syntax (**text**)
2. Do NOT add source numbers like [1] or [2]
3. Just use bold to highlight important information from the sources

Example:
"inZOI Forum은 **Discourse 기반 커뮤니티 플랫폼**입니다. **Live Ops Team 2**에서 운영하고 있습니다."

#Context: 
{context}

#Question:
{question}

#Answer:"""
        )
        
        # 7. LLM 생성
        self.llm = ChatOpenAI(model_name="gpt-4o-mini", temperature=0)
        
        # 8. 체인 생성
        self.chain = (
            {"context": self.retriever, "question": RunnablePassthrough()}
            | prompt
            | self.llm
            | StrOutputParser()
        )
        print("✅ RAG Chain initialized successfully")
        
    def _extract_wiki_url(self, content: str):
        """Wiki URL 추출"""
        # Wiki 출처 패턴: **Wiki 출처**: https://...
        pattern = r'\*\*Wiki 출처\*\*:\s*(https://krafton\.atlassian\.net/wiki/[^\s\n]+)'
        match = re.search(pattern, content)
        if match:
            return match.group(1)
        return None
    
    def _extract_section_title(self, content: str):
        """섹션 제목 추출"""
        # ## 으로 시작하는 제목 찾기
        lines = content.split('\n')
        for line in lines:
            if line.startswith('##') and not line.startswith('###'):
                return line.replace('##', '').strip()
        return "inZOI Forum Documentation"
    
    def _get_full_section_by_url(self, wiki_url: str):
        """Wiki URL에 해당하는 전체 섹션 추출"""
        if not self.full_document or not wiki_url:
            return None
        
        try:
            # Wiki URL 위치 찾기
            url_pattern = f'**Wiki 출처**: {wiki_url}'
            url_pos = self.full_document.find(url_pattern)
            
            if url_pos == -1:
                print(f"⚠️ Wiki URL not found in document: {wiki_url}")
                return None
            
            # 역방향으로 ## 섹션 제목 찾기
            before_content = self.full_document[:url_pos]
            lines_before = before_content.split('\n')
            
            section_start_idx = -1
            for i in range(len(lines_before) - 1, -1, -1):
                if lines_before[i].startswith('## ') and not lines_before[i].startswith('###'):
                    section_start_idx = sum(len(line) + 1 for line in lines_before[:i])  # +1 for newline
                    break
            
            if section_start_idx == -1:
                print(f"⚠️ Section start not found for URL: {wiki_url}")
                return None
            
            # 다음 ## 섹션 또는 --- 구분선 찾기 (섹션 끝)
            after_url = self.full_document[url_pos:]
            next_section_patterns = ['\n---\n\n## ', '\n## ']
            section_end_idx = len(self.full_document)
            
            for pattern in next_section_patterns:
                pattern_pos = after_url.find(pattern)
                if pattern_pos != -1:
                    section_end_idx = url_pos + pattern_pos
                    break
            
            # 전체 섹션 추출
            full_section = self.full_document[section_start_idx:section_end_idx].strip()
            print(f"✅ Extracted section: {len(full_section)} chars")
            return full_section
            
        except Exception as e:
            print(f"❌ Error extracting section for {wiki_url}: {str(e)}")
            return None
    
    def query(self, question: str):
        """질문에 대한 답변 생성 (Wiki API 실시간 호출)"""
        if not self.chain:
            raise Exception("RAG Chain not initialized. Call initialize() first.")
        
        # 답변 생성
        answer = self.chain.invoke(question)
        
        # 관련 문서 검색 (Score 포함)
        docs_and_scores = self.vectorstore.similarity_search_with_score(question, k=5)
        sources = []
        seen_urls_with_content = {}  # URL별로 컨텐츠 저장
        
        for idx, (doc, score) in enumerate(docs_and_scores):
            chunk_content = doc.page_content
            
            # 청크에서 Wiki URL 추출 (없으면 전체 문서에서 찾기)
            wiki_url = self._extract_wiki_url(chunk_content)
            
            # 청크에 URL이 없으면 전체 문서에서 이 청크가 속한 섹션의 URL 찾기
            if not wiki_url and self.full_document:
                wiki_url = self._find_section_url_for_chunk(chunk_content)
            
            section_title = self._extract_section_title(chunk_content)
            
            # 🌐 Wiki URL이 있으면 실시간으로 Wiki 페이지 가져오기
            wiki_page = None
            if wiki_url:
                # 이미 처리한 URL인지 확인
                if wiki_url in seen_urls_with_content:
                    # 같은 URL의 전체 섹션을 이미 가져왔으므로 건너뛰기
                    print(f"⏭️ Skipping duplicate URL: {wiki_url}")
                    continue
                
                print(f"\n🌐 Fetching real-time Wiki content from: {wiki_url}")
                try:
                    # asyncio를 동기 방식으로 실행
                    import nest_asyncio
                    nest_asyncio.apply()
                    
                    loop = asyncio.get_event_loop()
                    wiki_page = loop.run_until_complete(
                        self.atlassian_client.get_page_content(wiki_url)
                    )
                except Exception as e:
                    print(f"❌ Error fetching Wiki page: {str(e)}")
                    wiki_page = None
            
            # Wiki 페이지를 가져왔으면 실제 내용 사용, 아니면 txt 파일의 섹션 사용
            if wiki_page:
                wiki_content = wiki_page['content']
                section_title = wiki_page['title']
                print(f"✅ Using real-time Wiki content: {len(wiki_content)} chars")
            else:
                # Fallback: txt 파일에서 전체 섹션 가져오기
                print(f"⚠️ Fallback to txt file content")
                full_section = self._get_full_section_by_url(wiki_url) if wiki_url else None
                wiki_content = full_section if full_section else chunk_content
                
                # 섹션 제목도 다시 추출
                if full_section:
                    section_title = self._extract_section_title(full_section)
            
            # URL과 내용을 기록 (중복 방지)
            if wiki_url:
                seen_urls_with_content[wiki_url] = wiki_content
            
            # 답변에서 사용된 부분 찾기 (bold로 감싼 텍스트)
            used_snippets = self._find_used_snippets_in_content(answer, wiki_content, chunk_content)
            
            # Determine type
            source_type = "wiki" if wiki_url else "file"
            if "slack" in section_title.lower():
                source_type = "slack"
                
            # Calculate relevance (convert distance to percentage roughly)
            # FAISS L2 distance: lower is better. 0 is exact match.
            # Simple heuristic: max(0, 100 - distance * 100) or similar
            # Usually distance is around 0.3-0.5 for good matches with OpenAI embeddings
            relevance = max(0, int((1 - score) * 100)) if score < 1 else max(0, int((2 - score) * 50))
            
            # 디버그 로그
            print(f"\n📄 Source {idx + 1}:")
            print(f"  - Title: {section_title}")
            print(f"  - URL: {wiki_url}")
            print(f"  - Type: {source_type}")
            print(f"  - Score: {score} -> Relevance: {relevance}%")
            print(f"  - Content length: {len(wiki_content)} chars")
            print(f"  - Using real-time Wiki: {wiki_page is not None}")
            print(f"  - Used snippets: {len(used_snippets)} found")
            
            sources.append({
                "id": str(idx + 1),
                "type": source_type,
                "title": section_title,
                "excerpt": chunk_content[:300] + "..." if len(chunk_content) > 300 else chunk_content,
                "relevance": relevance,
                "url": wiki_url or "https://krafton.atlassian.net/wiki/spaces/GPS/pages/560169511",
                "content": wiki_content,  # 내부 로직용
                "used_snippets": used_snippets  # 내부 로직용
            })
        
        print(f"\n✅ Returning {len(sources)} sources")
        
        # 답변에 실제로 사용된 소스만 필터링 (Optional: 현재는 모든 소스 반환하되 순서대로)
        # sources_with_snippets = [s for s in sources if s.get('used_snippets') and len(s['used_snippets']) > 0]
        
        return {
            "answer": answer,
            "sources": sources
        }
    
    def _find_used_snippets_in_content(self, answer: str, wiki_content: str, chunk_content: str):
        """답변에서 bold 처리된 텍스트를 찾아서 wiki_content에서의 위치 반환"""
        import re
        
        # 답변에서 **bold** 텍스트 추출
        bold_pattern = r'\*\*([^*]+)\*\*'
        bold_texts = re.findall(bold_pattern, answer)
        
        print(f"🔍 Debug - Answer has {len(bold_texts)} bold texts")
        if bold_texts:
            print(f"   First bold: {bold_texts[0][:50]}...")
        
        used_snippets = []
        
        for bold_text in bold_texts:
            # 정리: 앞뒤 공백 제거, 소문자로 비교
            clean_bold = bold_text.strip()
            
            # wiki_content에서 해당 텍스트의 위치 찾기 (대소문자 무시)
            content_lower = wiki_content.lower()
            bold_lower = clean_bold.lower()
            
            pos = 0
            found_in_this_content = False
            while True:
                idx = content_lower.find(bold_lower, pos)
                if idx == -1:
                    break
                
                found_in_this_content = True
                # 원본 텍스트 (대소문자 보존)
                original_text = wiki_content[idx:idx + len(clean_bold)]
                
                # 컨텍스트 포함 (앞뒤 100자)
                start = max(0, idx - 100)
                end = min(len(wiki_content), idx + len(clean_bold) + 100)
                context = wiki_content[start:end]
                
                used_snippets.append({
                    "text": original_text,
                    "start": idx,
                    "end": idx + len(clean_bold),
                    "context": context
                })
                
                pos = idx + 1  # 다음 출현 위치 찾기
            
            if found_in_this_content:
                print(f"   ✓ Found '{clean_bold[:30]}...' in content")
            else:
                print(f"   ✗ NOT found '{clean_bold[:30]}...' in content")
        
        return used_snippets
    
    def _find_section_url_for_chunk(self, chunk_content: str) -> str:
        """청크가 속한 섹션의 Wiki URL 찾기"""
        if not self.full_document:
            return None
        
        try:
            # 전체 문서에서 이 청크의 위치 찾기
            chunk_start = chunk_content[:100]  # 청크의 시작 100자
            pos = self.full_document.find(chunk_start)
            
            if pos == -1:
                return None
            
            # 청크 위치에서 역방향으로 가장 가까운 Wiki URL 찾기
            before_chunk = self.full_document[:pos]
            pattern = r'\*\*Wiki 출처\*\*:\s*(https://krafton\.atlassian\.net/wiki/[^\s\n]+)'
            matches = list(re.finditer(pattern, before_chunk))
            
            if matches:
                # 가장 마지막(가장 가까운) URL 반환
                return matches[-1].group(1)
            
            return None
        except Exception as e:
            print(f"❌ Error finding section URL: {str(e)}")
            return None
    
    def _create_sample_data(self, data_path):
        """샘플 데이터 생성"""
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        sample_text = """
# 인공지능과 머신러닝

인공지능(AI)은 인간의 학습능력, 추론능력, 지각능력을 인공적으로 구현한 컴퓨터 시스템입니다.
머신러닝은 인공지능의 한 분야로, 명시적으로 프로그래밍하지 않아도 컴퓨터가 학습할 수 있도록 하는 기술입니다.

## 딥러닝
딥러닝은 머신러닝의 한 종류로, 인공신경망을 기반으로 합니다.
여러 층의 신경망을 사용하여 복잡한 패턴을 학습할 수 있습니다.

## 자연어 처리
자연어 처리(NLP)는 인간의 언어를 컴퓨터가 이해하고 처리할 수 있도록 하는 기술입니다.
GPT와 같은 대규모 언어모델이 이 분야의 대표적인 예시입니다.
"""
        with open(data_path, "w", encoding="utf-8") as f:
            f.write(sample_text)
        print(f"✅ Created sample data at {data_path}")

    # ==================== 프로젝트별 벡터스토어 관리 (OpenSearch) ====================
    
    def get_or_create_project_vectorstore(self, project_id: str) -> Optional[OpenSearchVectorSearch]:
        """프로젝트별 OpenSearch 벡터스토어 가져오기/생성"""
        # 메모리 캐시에 이미 로드되어 있으면 반환
        if project_id in self.project_vectorstores:
            return self.project_vectorstores[project_id]
        
        # OpenSearch 인덱스 이름: rag-project-{project_id}
        index_name = f"rag-project-{project_id}"
        
        # 인덱스 생성 (없으면 자동 생성)
        self.opensearch_client.create_index_if_not_exists(index_name)
        
        # OpenSearchVectorSearch 객체 생성
        try:
            vectorstore = OpenSearchVectorSearch(
                index_name=index_name,
                embedding_function=self.embeddings,
                opensearch_url=self.opensearch_url,
                http_auth=self.opensearch_auth,
                use_ssl=self.opensearch_url.startswith("https://") if self.opensearch_url else True,
                verify_certs=True,
                connection_class=RequestsHttpConnection
                # vector_field와 text_field는 기본값 사용 (vector_field, text)
            )
            
            # 캐시에 저장
            self.project_vectorstores[project_id] = vectorstore
            print(f"✅ Connected to OpenSearch index for project: {index_name}")
            
            return vectorstore
        except Exception as e:
            print(f"❌ Error creating vectorstore for {project_id}: {e}")
            return None
    
    async def add_wiki_by_search(self, project_id: str, base_url: str, keyword: str, max_pages: int = 10) -> dict:
        """Wiki에서 키워드로 검색하여 관련 페이지들을 프로젝트 벡터스토어에 추가
        
        Args:
            project_id: 프로젝트 ID
            base_url: Confluence base URL (예: https://krafton.atlassian.net)
            keyword: 검색 키워드 (페이지 제목 및 내용에서 검색)
            max_pages: 최대 추가할 페이지 수
            
        Returns:
            {
                "status": "success" | "error",
                "pages_found": int,
                "chunks_added": int,
                "titles": List[str],
                "message": str
            }
        """
        try:
            print(f"\n🔍 Searching Wiki for keyword: '{keyword}'")
            print(f"   Base URL: {base_url}")
            print(f"   Max pages: {max_pages}")
            
            # 1️⃣ Wiki 검색
            search_results = await self.atlassian_client.search_wiki_pages(
                base_url=base_url,
                keyword=keyword,
                max_results=max_pages
            )
            
            if not search_results:
                return {
                    "status": "error",
                    "pages_found": 0,
                    "chunks_added": 0,
                    "titles": [],
                    "message": f"검색 결과가 없습니다. 키워드: '{keyword}'"
                }
            
            print(f"✅ Found {len(search_results)} pages")
            
            # 2️⃣ 각 페이지의 내용 가져오기
            page_ids = [page["page_id"] for page in search_results]
            pages_content = await self.atlassian_client.get_multiple_pages_content(
                page_ids=page_ids,
                base_url=base_url
            )
            
            if not pages_content:
                return {
                    "status": "error",
                    "pages_found": len(search_results),
                    "chunks_added": 0,
                    "titles": [],
                    "message": "페이지 내용을 가져오지 못했습니다."
                }
            
            print(f"✅ Fetched content for {len(pages_content)} pages")
            
            # 3️⃣ 텍스트 분할 (Chunking)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=800,
                chunk_overlap=100,
                separators=["\n\n## ", "\n## ", "\n### ", "\n\n", "\n", " ", ""]
            )
            
            all_split_docs = []
            titles = []
            
            for page in pages_content:
                # Document 객체 생성 (메타데이터 포함)
                docs = [Document(
                    page_content=page['content'],
                    metadata={
                        "source": page['url'],
                        "title": page['title'],
                        "project_id": project_id,
                        "type": "wiki",
                        "added_at": datetime.now().isoformat(),
                        "last_updated": page.get('last_updated', ''),
                        "search_keyword": keyword
                    }
                )]
                
                split_docs = text_splitter.split_documents(docs)
                all_split_docs.extend(split_docs)
                titles.append(page['title'])
                
                print(f"   📄 {page['title']}: {len(split_docs)} chunks")
            
            print(f"📄 Total: {len(all_split_docs)} chunks from {len(pages_content)} pages")
            
            # 4️⃣ 임베딩 생성 및 벡터스토어에 추가
            if self.embeddings is None:
                self.embeddings = OpenAIEmbeddings()
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if vectorstore is None:
                return {
                    "status": "error",
                    "pages_found": len(search_results),
                    "chunks_added": 0,
                    "titles": titles,
                    "message": "Failed to create vectorstore"
                }
            
            # OpenSearch에 문서 추가 (배치 처리로 진행률 표시)
            print(f"🔄 Embedding {len(all_split_docs)} chunks to OpenSearch...")
            batch_size = 400  # OpenSearch bulk_size 제한을 고려한 배치 크기
            for i in range(0, len(all_split_docs), batch_size):
                batch = all_split_docs[i:i+batch_size]
                vectorstore.add_documents(batch)
                print(f"   ✓ Progress: {min(i+batch_size, len(all_split_docs))}/{len(all_split_docs)} chunks processed")
            
            print(f"✅ Successfully added {len(pages_content)} Wiki pages to project {project_id}")
            
            return {
                "status": "success",
                "pages_found": len(search_results),
                "chunks_added": len(all_split_docs),
                "titles": titles,
                "message": f"키워드 '{keyword}'로 {len(pages_content)}개 페이지, {len(all_split_docs)}개 청크 추가 완료"
            }
            
        except Exception as e:
            print(f"❌ Error searching and adding Wiki documents: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "status": "error",
                "pages_found": 0,
                "chunks_added": 0,
                "titles": [],
                "message": f"Error: {str(e)}"
            }
    
    async def add_wiki_document(self, project_id: str, wiki_url: str) -> dict:
        """Wiki URL에서 콘텐츠를 가져와 프로젝트 벡터스토어에 추가
        
        Args:
            project_id: 프로젝트 ID
            wiki_url: Confluence Wiki 페이지 URL
            
        Returns:
            {
                "status": "success" | "error",
                "chunks_added": int,
                "title": str,
                "message": str
            }
        """
        try:
            print(f"\n🚀 Adding Wiki document to project {project_id}")
            print(f"   URL: {wiki_url}")
            
            # 1️⃣ Wiki 콘텐츠 가져오기
            wiki_content = await self.atlassian_client.get_page_content(wiki_url)
            
            if not wiki_content:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "title": "",
                    "titles": [],
                    "pages_found": 0,
                    "message": f"Failed to fetch wiki page: {wiki_url}"
                }
            
            print(f"✅ Fetched Wiki page: {wiki_content['title']}")
            print(f"   Content length: {len(wiki_content['content'])} chars")
            
            # 2️⃣ 텍스트 분할 (Chunking)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=800,
                chunk_overlap=100,
                separators=["\n\n## ", "\n## ", "\n### ", "\n\n", "\n", " ", ""]
            )
            
            # Document 객체 생성 (메타데이터 포함)
            docs = [Document(
                page_content=wiki_content['content'],
                metadata={
                    "source": wiki_url,
                    "title": wiki_content['title'],
                    "project_id": project_id,
                    "type": "wiki",
                    "added_at": datetime.now().isoformat(),
                    "last_updated": wiki_content.get('last_updated', '')
                }
            )]
            
            split_docs = text_splitter.split_documents(docs)
            print(f"📄 Split into {len(split_docs)} chunks")
            
            # 3️⃣ 임베딩 생성 및 벡터스토어에 추가
            if self.embeddings is None:
                self.embeddings = OpenAIEmbeddings()
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if vectorstore is None:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "title": "",
                    "titles": [],
                    "pages_found": 0,
                    "message": "Failed to create vectorstore"
                }
            
            # OpenSearch에 문서 추가 (배치 처리)
            print(f"🔄 Embedding {len(split_docs)} chunks to OpenSearch...")
            batch_size = 400
            if len(split_docs) > batch_size:
                for i in range(0, len(split_docs), batch_size):
                    batch = split_docs[i:i+batch_size]
                    vectorstore.add_documents(batch)
                    print(f"   ✓ Progress: {min(i+batch_size, len(split_docs))}/{len(split_docs)} chunks processed")
            else:
                vectorstore.add_documents(split_docs)
            
            print(f"✅ Successfully added Wiki document to project {project_id}")
            
            return {
                "status": "success",
                "chunks_added": len(split_docs),
                "title": wiki_content['title'],
                "titles": [wiki_content['title']],  # 리스트 형식으로 추가
                "pages_found": 1,
                "message": f"Successfully embedded {len(split_docs)} chunks from '{wiki_content['title']}'"
            }
            
        except Exception as e:
            print(f"❌ Error adding Wiki document: {str(e)}")
            return {
                "status": "error",
                "chunks_added": 0,
                "title": "",
                "titles": [],
                "pages_found": 0,
                "message": f"Error: {str(e)}"
            }
    
    async def add_slack_messages(
        self,
        project_id: str,
        channel_name: str,
        days: int = 30,
        custom_title: str = None
    ) -> dict:
        """Slack 채널의 메시지를 가져와 프로젝트 벡터스토어에 추가
        
        Args:
            project_id: 프로젝트 ID
            channel_name: Slack 채널 이름 (예: "general", "#engineering")
            days: 가져올 메시지 기간 (일 단위, 기본 30일)
            
        Returns:
            {
                "status": "success" | "error",
                "chunks_added": int,
                "title": str,
                "message": str,
                "messages_count": int
            }
        """
        try:
            print(f"\n🚀 Adding Slack messages to project {project_id}")
            print(f"   Channel: #{channel_name}")
            print(f"   Days: {days}")
            
            # 1️⃣ Slack 클라이언트 초기화 (필요시)
            if self.slack_client is None:
                self.slack_client = SlackClient()
            
            # 2️⃣ Slack 메시지 가져오기
            formatted_messages = self.slack_client.fetch_channel_content(
                channel_name_or_url=channel_name,
                days=days,
                limit=100  # 테스트용: 1000 → 100개로 제한
            )
            
            if not formatted_messages:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "title": "",
                    "message": f"No messages found in channel #{channel_name}",
                    "messages_count": 0
                }
            
            print(f"✅ Fetched {len(formatted_messages)} messages from #{channel_name}")
            
            # 제목 결정: custom_title이 있으면 사용, 없으면 채널 이름
            if custom_title and custom_title.strip():
                display_title = custom_title.strip()
                print(f"📝 Using custom title: {display_title}")
            else:
                # 첫 번째 메시지가 있으면 그 내용의 앞부분을 제목으로
                if formatted_messages and formatted_messages[0].get("text"):
                    first_msg_text = formatted_messages[0]["text"]
                    # [Slack #channel] 부분 제거하고 첫 줄만 가져오기
                    lines = first_msg_text.split('\n')
                    for line in lines:
                        if line and not line.startswith('[Slack') and not line.startswith('From:') and not line.startswith('Date:'):
                            display_title = line[:50] + ('...' if len(line) > 50 else '')
                            break
                    else:
                        display_title = f"#{channel_name}"
                else:
                    display_title = f"#{channel_name}"
                print(f"📝 Auto-generated title: {display_title}")
            
            # 3️⃣ Document 객체로 변환 (제목을 메타데이터에 포함)
            documents = []
            for msg in formatted_messages:
                doc = Document(
                    page_content=msg["text"],
                    metadata={
                        **msg["metadata"],
                        "project_id": project_id,
                        "display_title": display_title,  # 사용자 정의 제목 저장
                        "added_at": datetime.now().isoformat()
                    }
                )
                documents.append(doc)
            
            # 4️⃣ 텍스트 분할 (Chunking) - 각 메시지가 이미 작으므로 가볍게 분할
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,  # Slack 메시지는 보통 짧으므로 큰 chunk size
                chunk_overlap=50,
                separators=["\n\n", "\n", " ", ""]
            )
            
            split_docs = text_splitter.split_documents(documents)
            print(f"📄 Split into {len(split_docs)} chunks")
            
            # 5️⃣ 임베딩 생성 및 벡터스토어에 추가
            if self.embeddings is None:
                self.embeddings = OpenAIEmbeddings()
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if vectorstore is None:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "title": "",
                    "message": "Failed to create vectorstore",
                    "messages_count": 0
                }
            
            # OpenSearch에 문서 추가 (배치 처리로 진행률 표시)
            print(f"🔄 Embedding {len(split_docs)} chunks to OpenSearch...")
            batch_size = 400  # OpenSearch bulk_size 제한을 고려한 배치 크기
            for i in range(0, len(split_docs), batch_size):
                batch = split_docs[i:i+batch_size]
                vectorstore.add_documents(batch)
                print(f"   ✓ Progress: {min(i+batch_size, len(split_docs))}/{len(split_docs)} chunks processed")
            
            print(f"✅ Successfully added Slack messages to project {project_id}")
            
            return {
                "status": "success",
                "chunks_added": len(split_docs),
                "title": display_title,
                "message": f"Successfully embedded {len(split_docs)} chunks from {len(formatted_messages)} messages",
                "messages_count": len(formatted_messages)
            }
            
        except ValueError as e:
            # Slack 관련 에러 (채널 없음, 권한 없음 등)
            print(f"❌ Slack error: {str(e)}")
            return {
                "status": "error",
                "chunks_added": 0,
                "title": "",
                "message": str(e),
                "messages_count": 0
            }
        except Exception as e:
            print(f"❌ Error adding Slack messages: {str(e)}")
            return {
                "status": "error",
                "chunks_added": 0,
                "title": "",
                "message": f"Error: {str(e)}",
                "messages_count": 0
            }
    
    async def add_jira_issues(
        self,
        project_id: str,
        issues: List[Dict],
        source_type: str = "sprint"
    ) -> dict:
        """Jira 이슈들을 프로젝트 벡터스토어에 추가 (계층 구조 포함)
        
        Args:
            project_id: 프로젝트 ID
            issues: Jira 이슈 리스트 (계층 구조)
            source_type: "sprint" 또는 "epic"
            
        Returns:
            {
                "status": "success" | "error",
                "chunks_added": int,
                "issues_count": int,
                "title": str,
                "message": str,
                "hierarchy": List[Dict]  # 계층 구조 정보
            }
        """
        try:
            print(f"\n🚀 Adding Jira issues to project {project_id}")
            print(f"   Source type: {source_type}")
            print(f"   Issues count: {len(issues)}")
            
            if not issues:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "issues_count": 0,
                    "title": "",
                    "message": "No issues found",
                    "hierarchy": []
                }
            
            # 재귀적으로 모든 이슈를 평탄화 (flattened list)
            def flatten_issues(issue_list, parent_key=None, depth=0):
                flat = []
                for issue in issue_list:
                    # 이슈 정보 복사
                    issue_copy = issue.copy()
                    issue_copy["depth"] = depth
                    issue_copy["parent_key"] = parent_key
                    
                    # children은 평탄화된 리스트에서 제거 (메타데이터에만 유지)
                    children = issue_copy.pop("children", [])
                    flat.append(issue_copy)
                    
                    # 자식 이슈들 재귀 처리
                    if children:
                        flat.extend(flatten_issues(children, issue["key"], depth + 1))
                
                return flat
            
            flat_issues = flatten_issues(issues)
            print(f"📊 Flattened {len(flat_issues)} issues (including children)")
            
            # Document 객체로 변환
            documents = []
            for issue in flat_issues:
                # 이슈 내용 포맷팅
                content_parts = [
                    f"[Jira {issue['type']}: {issue['key']}]",
                    f"Title: {issue['title']}",
                    f"Status: {issue['status']}",
                    f"Priority: {issue['priority']}",
                    f"Assignee: {issue['assignee']}",
                    f"Reporter: {issue['reporter']}",
                    ""
                ]
                
                # Description 추가
                if issue.get("description"):
                    content_parts.append("Description:")
                    content_parts.append(issue["description"])
                    content_parts.append("")
                
                # 댓글 추가
                if issue.get("comments"):
                    content_parts.append(f"Comments ({len(issue['comments'])}):")
                    for i, comment in enumerate(issue["comments"], 1):
                        content_parts.append(f"  [{i}] {comment['author']} ({comment['created']}):")
                        content_parts.append(f"      {comment['body']}")
                    content_parts.append("")
                
                content = "\n".join(content_parts)
                
                # 메타데이터 생성
                metadata = {
                    "project_id": project_id,
                    "source_type": "jira",
                    "jira_source_type": source_type,  # sprint 또는 epic
                    "issue_key": issue["key"],
                    "issue_type": issue["type"],
                    "issue_title": issue["title"],
                    "issue_status": issue["status"],
                    "issue_priority": issue["priority"],
                    "issue_url": issue["url"],
                    "depth": issue["depth"],
                    "parent_key": issue.get("parent_key") or "",
                    "added_at": datetime.now().isoformat()
                }
                
                doc = Document(
                    page_content=content,
                    metadata=metadata
                )
                documents.append(doc)
            
            # 텍스트 분할 (Chunking)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1500,  # Jira 이슈는 내용이 길 수 있음
                chunk_overlap=100,
                separators=["\n\n", "\n", " ", ""]
            )
            
            split_docs = text_splitter.split_documents(documents)
            print(f"📄 Split into {len(split_docs)} chunks")
            
            # 임베딩 생성 및 벡터스토어에 추가
            if self.embeddings is None:
                self.embeddings = OpenAIEmbeddings()
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if vectorstore is None:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "issues_count": 0,
                    "title": "",
                    "message": "Failed to create vectorstore",
                    "hierarchy": []
                }
            
            # OpenSearch에 문서 추가
            print(f"🔄 Embedding {len(split_docs)} chunks to OpenSearch...")
            batch_size = 400
            for i in range(0, len(split_docs), batch_size):
                batch = split_docs[i:i+batch_size]
                vectorstore.add_documents(batch)
                print(f"   ✓ Progress: {min(i+batch_size, len(split_docs))}/{len(split_docs)} chunks processed")
            
            # 제목 생성
            root_issue = issues[0] if issues else {"key": "Unknown", "title": "Jira Issues"}
            title = f"{root_issue['key']}: {root_issue['title']}"
            
            print(f"✅ Successfully added Jira issues to project {project_id}")
            
            return {
                "status": "success",
                "chunks_added": len(split_docs),
                "issues_count": len(flat_issues),
                "title": title,
                "message": f"Successfully embedded {len(split_docs)} chunks from {len(flat_issues)} issues",
                "hierarchy": issues  # 원본 계층 구조 반환
            }
            
        except Exception as e:
            print(f"❌ Error adding Jira issues: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "status": "error",
                "chunks_added": 0,
                "issues_count": 0,
                "title": "",
                "message": f"Error: {str(e)}",
                "hierarchy": []
            }
    
    async def add_web_document(self, project_id: str, title: str, content: str, url: str) -> dict:
        """웹 크롤링된 문서를 프로젝트 벡터스토어에 추가
        
        Args:
            project_id: 프로젝트 ID
            title: 페이지 제목
            content: 페이지 본문 텍스트
            url: 페이지 URL
            
        Returns:
            {
                "status": "success" | "error",
                "chunks_added": int,
                "message": str
            }
        """
        try:
            print(f"🌐 Adding web document to project {project_id}: {title}")
            
            # 1️⃣ Document 객체 생성
            document = Document(
                page_content=content,
                metadata={
                    "source": url,
                    "type": "web",
                    "title": title,
                    "project_id": project_id,
                    "url": url,
                    "added_at": datetime.now().isoformat()
                }
            )
            
            # 2️⃣ 텍스트 분할 (Chunking)
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=100,
                separators=["\n\n", "\n", ". ", " ", ""]
            )
            
            split_docs = text_splitter.split_documents([document])
            print(f"📄 Split into {len(split_docs)} chunks")
            
            # 3️⃣ 임베딩 생성 및 벡터스토어에 추가
            if self.embeddings is None:
                self.embeddings = OpenAIEmbeddings()
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if vectorstore is None:
                return {
                    "status": "error",
                    "chunks_added": 0,
                    "message": "Failed to create vectorstore"
                }
            
            # OpenSearch에 문서 추가 (배치 처리)
            print(f"🔄 Embedding {len(split_docs)} chunks to OpenSearch...")
            batch_size = 400
            if len(split_docs) > batch_size:
                for i in range(0, len(split_docs), batch_size):
                    batch = split_docs[i:i+batch_size]
                    vectorstore.add_documents(batch)
                    print(f"   ✓ Progress: {min(i+batch_size, len(split_docs))}/{len(split_docs)} chunks processed")
            else:
                vectorstore.add_documents(split_docs)
            print(f"✅ Successfully added web document to project {project_id}")
            
            return {
                "status": "success",
                "chunks_added": len(split_docs),
                "message": f"Successfully embedded {len(split_docs)} chunks"
            }
            
        except Exception as e:
            print(f"❌ Error adding web document: {str(e)}")
            return {
                "status": "error",
                "chunks_added": 0,
                "message": f"Error: {str(e)}"
            }
    
    def query_project(self, project_id: str, question: str, source_ids: list = None) -> dict:
        """프로젝트 컨텍스트에서 질문에 대한 답변 생성
        
        Args:
            project_id: 프로젝트 ID
            question: 질문
            source_ids: 검색할 소스 ID 목록 (None이면 전체 검색)
            
        Returns:
            {"answer": str, "sources": list}
        """
        try:
            print(f"📊 query_project called: project_id={project_id}, question={question}, source_ids={source_ids}")
            
            vectorstore = self.get_or_create_project_vectorstore(project_id)
            
            if not vectorstore:
                print(f"⚠️ No vectorstore found for project {project_id}")
                return {
                    "answer": "이 프로젝트에 아직 데이터 소스가 없습니다. Wiki URL을 추가해주세요.",
                    "sources": []
                }
            
            print(f"✅ Vectorstore loaded for project {project_id}")
            
            # 소스 필터링이 있는 경우 직접 OpenSearch 쿼리 생성
            if source_ids:
                print(f"🔍 Applying source filter: {source_ids}")
                
                # OpenSearch DSL 쿼리로 직접 필터링
                index_name = f"rag-project-{project_id}"
                
                # 필터된 벡터 검색 쿼리
                query_vector = self.embeddings.embed_query(question)
                
                search_query = {
                    "size": 5,
                    "query": {
                        "script_score": {
                            "query": {
                                "bool": {
                                    "filter": [
                                        {
                                            "terms": {
                                                "metadata.source": source_ids
                                            }
                                        }
                                    ]
                                }
                            },
                            "script": {
                                "source": "knn_score",
                                "lang": "knn",
                                "params": {
                                    "field": "vector_field",
                                    "query_value": query_vector,
                                    "space_type": "l2"
                                }
                            }
                        }
                    }
                }
                
                print(f"🔍 OpenSearch query filter: {search_query['query']['script_score']['query']}")
                response = self.opensearch_client.client.search(
                    index=index_name,
                    body=search_query
                )
                
                hits = response.get("hits", {}).get("hits", [])
                print(f"✅ Filtered search returned {len(hits)} documents")
                
                if not hits:
                    return {
                        "answer": "선택한 데이터 소스에서 관련 정보를 찾을 수 없습니다.",
                        "sources": []
                    }
                
                # Document 객체 생성
                from langchain_core.documents import Document
                docs = []
                for hit in hits:
                    content = hit["_source"].get("text", "")
                    metadata = hit["_source"].get("metadata", {})
                    docs.append(Document(page_content=content, metadata=metadata))
                
            else:
                print(f"🔍 Searching all sources")
                # 필터 없이 전체 검색
                docs = vectorstore.similarity_search(question, k=5)
                print(f"✅ Search returned {len(docs)} documents")
            
            # 검색된 문서가 없는 경우
            if not docs:
                return {
                    "answer": "선택한 데이터 소스에서 관련 정보를 찾을 수 없습니다." if source_ids else "관련 정보를 찾을 수 없습니다.",
                    "sources": []
                }
            
            # 컨텍스트 생성
            context = "\n\n".join([doc.page_content for doc in docs])
            print(f"✅ Context created: {len(context)} chars from {len(docs)} docs")
            
            # 프롬프트 템플릿
            prompt_text = f"""You are an assistant for question-answering tasks.
Use the following pieces of retrieved context to answer the question.
If you don't know the answer, just say that you don't know.
Answer in Korean with detailed information from the context.

IMPORTANT FORMATTING RULES:
1. When you reference specific information from the context, wrap it in **bold** using Markdown syntax (**text**)
2. DO NOT add source numbers like [1] or [2]
3. Just use bold to highlight important information from the sources
4. You MUST answer ONLY based on the provided context. DO NOT use your own knowledge.

#Context: 
{context}

#Question:
{question}

#Answer:"""
            
            # LLM
            if self.llm is None:
                print(f"🤖 Initializing LLM...")
                self.llm = ChatOpenAI(model_name="gpt-4o-mini", temperature=0)
            
            print(f"🚀 Invoking LLM...")
            answer = self.llm.invoke(prompt_text).content
            print(f"✅ Got answer: {len(answer)} chars")
            
            # 소스 정보 생성 (이미 검색한 docs 사용)
            print(f"📋 Creating source info...")
            sources = []
            seen_urls = set()
            
            for idx, doc in enumerate(docs):
                url = doc.metadata.get("source", "")
                
                # 중복 URL 제거
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                
                # Slack의 경우 개별 메시지 URL 사용
                display_url = doc.metadata.get("message_url") or url
                
                sources.append({
                    "id": str(idx + 1),
                    "type": doc.metadata.get("type", "wiki"),
                    "title": doc.metadata.get("title", "Untitled"),
                    "excerpt": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
                    "relevance": 90 - (idx * 10),  # 순서대로 관련도 점수
                    "url": display_url
                })
            
            print(f"✅ Returning {len(sources)} sources")
            
            return {
                "answer": answer,
                "sources": sources
            }
        except Exception as e:
            print(f"❌ Error in query_project: {str(e)}")
            import traceback
            traceback.print_exc()
            raise
    
    def get_project_sources(self, project_id: str) -> list:
        """프로젝트에 추가된 소스 목록 반환 (OpenSearch에서 조회)"""
        try:
            index_name = f"rag-project-{project_id}"
            
            # 인덱스가 존재하는지 확인
            if not self.opensearch_client.client.indices.exists(index=index_name):
                print(f"⚠️ Index does not exist: {index_name}")
                return []
            
            # OpenSearch에서 모든 문서의 메타데이터 조회 (aggregation 사용)
            # source URL별로 그룹화하여 중복 제거
            query = {
                "size": 0,  # 문서는 가져오지 않고 집계만
                "aggs": {
                    "unique_sources": {
                        "terms": {
                            "field": "metadata.source",  # keyword 타입이므로 .keyword 불필요
                            "size": 100  # 최대 100개 소스
                        },
                        "aggs": {
                            "latest_doc": {
                                "top_hits": {
                                    "size": 1,
                                    "sort": [{"metadata.added_at": {"order": "desc"}}],
                                    "_source": ["metadata"]
                                }
                            }
                        }
                    }
                }
            }
            
            response = self.opensearch_client.client.search(index=index_name, body=query)
            
            sources = []
            buckets = response.get("aggregations", {}).get("unique_sources", {}).get("buckets", [])
            
            print(f"🔍 Found {len(buckets)} unique sources in OpenSearch")
            
            for idx, bucket in enumerate(buckets):
                hits = bucket.get("latest_doc", {}).get("hits", {}).get("hits", [])
                if not hits:
                    continue
                
                metadata = hits[0].get("_source", {}).get("metadata", {})
                
                # 날짜 포맷팅
                added_at = metadata.get("added_at", "")
                if added_at:
                    try:
                        from datetime import datetime
                        dt = datetime.fromisoformat(added_at.replace('Z', '+00:00'))
                        last_synced = dt.strftime("%Y-%m-%d %H:%M")
                    except:
                        last_synced = "Unknown"
                else:
                    last_synced = "Unknown"
                
                # URL을 기반으로 고유한 ID 생성 (MD5 해시 사용)
                import hashlib
                source_url = metadata.get("source", "")
                source_id = hashlib.md5(source_url.encode()).hexdigest()[:16]
                
                sources.append({
                    "id": source_id,  # URL 기반 고유 ID
                    "type": metadata.get("type", "wiki"),
                    "title": metadata.get("display_title") or metadata.get("title", "Untitled"),
                    "url": source_url,
                    "lastSynced": last_synced,
                    "status": "ready"
                })
            
            print(f"✅ Returning {len(sources)} sources for project {project_id}")
            return sources
            
        except Exception as e:
            print(f"❌ Error getting project sources: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_source_content(self, project_id: str, source_id: str) -> dict:
        """특정 소스의 전체 컨텐츠 가져오기"""
        try:
            index_name = f"rag-project-{project_id}"
            
            # 인덱스가 존재하는지 확인
            if not self.opensearch_client.client.indices.exists(index=index_name):
                print(f"⚠️ Index does not exist: {index_name}")
                return {"error": "Index not found"}
            
            # source_id로 OpenSearch에서 직접 검색
            print(f"🔍 Searching for source_id: {source_id}")
            
            # 먼저 모든 소스 URL을 가져와서 해시 비교
            all_sources_query = {
                "size": 0,
                "aggs": {
                    "unique_sources": {
                        "terms": {
                            "field": "metadata.source",
                            "size": 1000
                        },
                        "aggs": {
                            "sample": {
                                "top_hits": {
                                    "size": 1,
                                    "_source": ["metadata"]
                                }
                            }
                        }
                    }
                }
            }
            
            response = self.opensearch_client.client.search(index=index_name, body=all_sources_query)
            buckets = response.get("aggregations", {}).get("unique_sources", {}).get("buckets", [])
            
            source_url = None
            source_info = None
            
            # 각 소스 URL의 해시를 계산해서 source_id와 비교
            import hashlib
            for bucket in buckets:
                url = bucket.get("key", "")
                url_hash = hashlib.md5(url.encode()).hexdigest()[:16]
                
                if url_hash == source_id:
                    source_url = url
                    # 메타데이터에서 정보 추출
                    hits = bucket.get("sample", {}).get("hits", {}).get("hits", [])
                    if hits:
                        metadata = hits[0].get("_source", {}).get("metadata", {})
                        source_info = {
                            "type": metadata.get("type", "wiki"),
                            "title": metadata.get("display_title") or metadata.get("title", "Untitled"),
                            "url": url
                        }
                    print(f"✅ Matched source_id {source_id} to URL: {url}")
                    break
            
            if not source_url:
                print(f"⚠️ Source not found by URL hash: {source_id}")
                print(f"🔄 Attempting to find by title from DB...")
                
                # DB에서 title 가져오기
                from database import SessionLocal, DataSource as DBDataSource
                db = SessionLocal()
                try:
                    db_source = db.query(DBDataSource).filter(
                        DBDataSource.source_id == source_id
                    ).first()
                    
                    if db_source:
                        print(f"📖 DB source found: title={db_source.title}")
                        # OpenSearch에서 title로 검색
                        title_query = {
                            "query": {
                                "match": {
                                    "metadata.title": {
                                        "query": db_source.title,
                                        "operator": "and"
                                    }
                                }
                            },
                            "size": 1,
                            "_source": ["metadata"]
                        }
                        
                        title_response = self.opensearch_client.client.search(index=index_name, body=title_query)
                        title_hits = title_response.get("hits", {}).get("hits", [])
                        
                        if title_hits:
                            metadata = title_hits[0].get("_source", {}).get("metadata", {})
                            source_url = metadata.get("source", "")
                            source_info = {
                                "type": metadata.get("type", "wiki"),
                                "title": metadata.get("display_title") or metadata.get("title", "Untitled"),
                                "url": source_url
                            }
                            print(f"✅ Found by title: {source_url}")
                        else:
                            print(f"❌ No match found by title either")
                finally:
                    db.close()
            
            if not source_url:
                print(f"⚠️ Source not found: {source_id}")
                return {"error": "Source not found"}
            
            print(f"✅ Using source URL: {source_url}")
            
            # 해당 source URL의 모든 문서 가져오기
            query = {
                "query": {
                    "term": {
                        "metadata.source": source_url
                    }
                },
                "size": 1000,  # 최대 1000개 청크
                "_source": ["text", "metadata"]
            }
            
            response = self.opensearch_client.client.search(index=index_name, body=query)
            hits = response.get("hits", {}).get("hits", [])
            
            print(f"🔍 Found {len(hits)} chunks for source {source_id}")
            
            # 청크들을 순서대로 결합
            chunks = []
            for hit in hits:
                source_data = hit.get("_source", {})
                chunks.append({
                    "text": source_data.get("text", ""),
                    "metadata": source_data.get("metadata", {})
                })
            
            # chunk_index가 있으면 정렬
            try:
                chunks.sort(key=lambda x: x["metadata"].get("chunk_index", 0))
            except Exception as sort_error:
                print(f"⚠️ Could not sort chunks: {sort_error}")
                # 정렬 실패해도 계속 진행
            
            # 전체 텍스트 결합
            full_text = "\n\n".join([chunk["text"] for chunk in chunks])
            
            return {
                "id": source_id,
                "type": source_info.get("type", "wiki") if source_info else "wiki",
                "title": source_info.get("title", "Untitled") if source_info else "Untitled",
                "url": source_url,
                "full_text": full_text,
                "chunks": chunks,
                "chunk_count": len(chunks)
            }
            
        except Exception as e:
            print(f"❌ Error getting source content: {e}")
            import traceback
            traceback.print_exc()
            return {"error": str(e)}
    
    def delete_project_vectorstore(self, project_id: str) -> bool:
        """프로젝트 벡터스토어 삭제 (OpenSearch 인덱스 삭제)"""
        try:
            # 메모리 캐시에서 제거
            if project_id in self.project_vectorstores:
                del self.project_vectorstores[project_id]
            
            # OpenSearch 인덱스 삭제
            index_name = f"rag-project-{project_id}"
            result = self.opensearch_client.delete_index(index_name)
            
            if result:
                print(f"🗑️ Deleted OpenSearch index for project: {project_id}")
            
            return result
        except Exception as e:
            print(f"❌ Error deleting vectorstore: {e}")
            return False
    
    def delete_project_source(self, project_id: str, source_url: str) -> bool:
        """프로젝트에서 특정 소스의 모든 문서 삭제 (OpenSearch에서 삭제)"""
        try:
            index_name = f"rag-project-{project_id}"
            
            # 인덱스가 존재하는지 확인
            if not self.opensearch_client.client.indices.exists(index=index_name):
                print(f"⚠️ Index does not exist: {index_name}")
                return False
            
            # 해당 소스의 모든 문서 삭제 (source URL로 필터링)
            delete_query = {
                "query": {
                    "term": {
                        "metadata.source": source_url
                    }
                }
            }
            
            response = self.opensearch_client.client.delete_by_query(
                index=index_name,
                body=delete_query
            )
            
            deleted_count = response.get("deleted", 0)
            print(f"🗑️ Deleted {deleted_count} documents from source: {source_url}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error deleting source: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def generate_group_title(self, keyword: str, sample_titles: list) -> str:
        """
        LLM을 사용하여 키워드와 크롤링된 페이지 제목들을 기반으로 적절한 그룹명 생성
        
        Args:
            keyword: 검색에 사용된 키워드
            sample_titles: 크롤링된 페이지 제목들 (최대 5개)
            
        Returns:
            생성된 그룹명
        """
        try:
            if self.llm is None:
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0.3
                )
            
            # 샘플 제목 준비 (최대 5개)
            sample_titles_str = "\n".join(f"- {title}" for title in sample_titles[:5])
            
            prompt = f"""You are a helpful assistant that creates descriptive folder names for organizing documents.

Given a search keyword and sample document titles, create a concise, descriptive folder name in Korean.

Search Keyword: {keyword}
Sample Document Titles:
{sample_titles_str}

Requirements:
1. The folder name should be in Korean
2. **MUST include the keyword "{keyword}" in the folder name** (translate to Korean if needed)
3. It should be descriptive and capture the main theme
4. Keep it under 50 characters
5. Make it professional and clear
6. Format suggestion: "[Keyword] + descriptive context" or "descriptive context + [Keyword]"

Examples:
- If keyword is "discourse" and documents are about community analysis → "Discourse 커뮤니티 분석 자료"
- If keyword is "react" and documents are about tutorials → "React 개발 가이드"

Return ONLY the folder name, nothing else."""

            response = await self.llm.ainvoke(prompt)
            group_title = response.content.strip()
            
            # 제목이 너무 길면 자르기
            if len(group_title) > 50:
                group_title = group_title[:47] + "..."
            
            print(f"✅ Generated group title: {group_title}")
            return group_title
            
        except Exception as e:
            print(f"⚠️ Error generating group title: {e}")
            # 실패 시 기본 포맷 사용
            return f"{keyword} 관련 자료"


