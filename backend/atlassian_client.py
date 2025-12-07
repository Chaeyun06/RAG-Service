"""
Atlassian Confluence Wiki 실시간 조회 클라이언트
"""
import os
import re
from typing import Optional, Dict, Any, List


class AtlassianClient:
    """Atlassian Confluence API 클라이언트"""
    
    def __init__(self):
        """초기화"""
        self.cloud_id = None
        self.page_cache = {}  # 페이지 캐시 (성능 최적화)
        self.base_url = None  # Wiki base URL
        self.auth_email = None
        self.auth_token = None
        self._load_credentials()
        print("✅ Atlassian Client initialized")
    
    def _load_credentials(self):
        """환경변수에서 Atlassian 인증 정보 로드"""
        self.auth_token = os.getenv("ATLASSIAN_API_TOKEN")
        self.auth_email = os.getenv("ATLASSIAN_EMAIL")
        
        if not self.auth_token or not self.auth_email:
            print("⚠️  Atlassian credentials not found. Set ATLASSIAN_API_TOKEN and ATLASSIAN_EMAIL")
        else:
            print(f"✅ Atlassian credentials loaded for: {self.auth_email}")
    
    def set_cloud_id(self, cloud_id: str):
        """Cloud ID 설정"""
        self.cloud_id = cloud_id
        print(f"🔧 Cloud ID set: {cloud_id}")
    
    def extract_page_id_from_url(self, url: str) -> Optional[str]:
        """Wiki URL에서 페이지 ID 추출
        
        예: https://krafton.atlassian.net/wiki/spaces/GPS/pages/560169511
        → 560169511
        """
        pattern = r'/pages/(\d+)'
        match = re.search(pattern, url)
        if match:
            return match.group(1)
        return None
    
    def extract_cloud_id_from_url(self, url: str) -> str:
        """Wiki URL에서 Cloud ID 추출
        
        예: https://krafton.atlassian.net/wiki/...
        → https://krafton.atlassian.net
        """
        pattern = r'(https://[^/]+\.atlassian\.net)'
        match = re.search(pattern, url)
        if match:
            base_url = match.group(1)
            self.base_url = base_url  # base_url 저장
            return base_url
        return url  # MCP tool이 URL을 직접 받을 수 있음
    
    async def search_wiki_pages(self, base_url: str, keyword: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """Confluence Wiki에서 키워드로 페이지 검색
        
        Args:
            base_url: Confluence base URL (예: https://krafton.atlassian.net)
            keyword: 검색 키워드 (페이지 제목 및 내용에서 검색)
            max_results: 최대 검색 결과 수
            
        Returns:
            검색된 페이지 정보 리스트
            [
                {
                    "page_id": "123456",
                    "title": "페이지 제목",
                    "url": "페이지 URL",
                    "space": "Space Key",
                    "excerpt": "검색 결과 요약"
                },
                ...
            ]
        """
        if not self.auth_token or not self.auth_email:
            print("❌ Atlassian credentials not set")
            return []
        
        try:
            import aiohttp
            from aiohttp import BasicAuth
            
            self.base_url = base_url
            
            # Confluence Search API v1 사용 (CQL)
            # CQL (Confluence Query Language)을 사용하여 검색
            search_url = f"{base_url}/wiki/rest/api/content/search"
            
            # CQL 쿼리: 텍스트 검색 (제목 + 내용)
            # 키워드의 특수문자 이스케이프 처리 (따옴표 이스케이프)
            escaped_keyword = keyword.replace('"', '\\"')
            cql_query = f'text ~ "{escaped_keyword}" and type=page'
            
            params = {
                "cql": cql_query,
                "limit": max_results,
                "expand": "space"
            }
            
            auth = BasicAuth(self.auth_email, self.auth_token)
            
            async with aiohttp.ClientSession() as session:
                print(f"🔍 Searching Confluence for: {keyword}")
                print(f"   URL: {search_url}")
                print(f"   CQL: {cql_query}")
                
                async with session.get(
                    search_url,
                    auth=auth,
                    params=params
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"❌ Search API Error ({response.status}): {error_text}")
                        return []
                    
                    data = await response.json()
                    results = data.get("results", [])
                    
                    print(f"✅ Found {len(results)} pages matching '{keyword}'")
                    
                    pages = []
                    for result in results:
                        # API v1의 응답 구조: 각 result가 직접 page 객체
                        if result.get("type") == "page":
                            page_id = result.get("id")
                            title = result.get("title", "Untitled")
                            space_key = result.get("space", {}).get("key", "")
                            
                            # 페이지 URL 생성
                            page_url = f"{base_url}/wiki/spaces/{space_key}/pages/{page_id}"
                            
                            pages.append({
                                "page_id": page_id,
                                "title": title,
                                "url": page_url,
                                "space": space_key,
                                "excerpt": result.get("excerpt", "")
                            })
                    
                    return pages
        
        except Exception as e:
            print(f"❌ Wiki search failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    async def get_page_content(self, wiki_url: str) -> Optional[Dict[str, Any]]:
        """Wiki URL로부터 페이지 내용 조회
        
        Args:
            wiki_url: Confluence Wiki 페이지 URL
            
        Returns:
            {
                "title": "페이지 제목",
                "content": "페이지 내용 (Markdown)",
                "url": "원본 URL",
                "last_updated": "업데이트 시간"
            }
        """
        # 캐시 확인
        if wiki_url in self.page_cache:
            print(f"📦 Cache hit for: {wiki_url}")
            return self.page_cache[wiki_url]
        
        try:
            print(f"🌐 Fetching Wiki page: {wiki_url}")
            
            # URL에서 페이지 ID 추출
            page_id = self.extract_page_id_from_url(wiki_url)
            if not page_id:
                print(f"❌ Could not extract page ID from URL: {wiki_url}")
                return None
            
            # Cloud ID 추출
            cloud_id = self.extract_cloud_id_from_url(wiki_url)
            
            # REST API를 사용하여 페이지 가져오기
            page_content = await self._fetch_via_rest_api(cloud_id, page_id)
            
            if page_content:
                # 캐시 저장
                self.page_cache[wiki_url] = page_content
                print(f"✅ Successfully fetched page: {page_content['title']}")
                return page_content
            
            return None
            
        except Exception as e:
            print(f"❌ Error fetching Wiki page {wiki_url}: {str(e)}")
            return None
    
    async def get_multiple_pages_content(self, page_ids: List[str], base_url: str) -> List[Dict[str, Any]]:
        """여러 Wiki 페이지의 내용을 한 번에 가져오기
        
        Args:
            page_ids: 페이지 ID 리스트
            base_url: Confluence base URL
            
        Returns:
            페이지 내용 리스트
        """
        pages = []
        
        for page_id in page_ids:
            try:
                page_content = await self._fetch_via_rest_api(base_url, page_id)
                if page_content:
                    pages.append(page_content)
            except Exception as e:
                print(f"⚠️  Failed to fetch page {page_id}: {str(e)}")
                continue
        
        return pages
    
    async def _fetch_via_rest_api(self, cloud_id: str, page_id: str) -> Optional[Dict[str, Any]]:
        """Confluence REST API를 통해 페이지 조회
        
        Note: Basic Auth 사용 (API 토큰)
        """
        import aiohttp
        
        if not self.auth_token or not self.auth_email:
            print("⚠️  Atlassian credentials not found. Set ATLASSIAN_API_TOKEN and ATLASSIAN_EMAIL")
            return None
        
        # cloud_id가 URL 형태면 그대로 사용
        base_url = cloud_id if cloud_id.startswith('http') else f"https://{cloud_id}"
        
        # Confluence REST API v2 사용
        api_url = f"{base_url}/wiki/api/v2/pages/{page_id}"
        
        try:
            async with aiohttp.ClientSession() as session:
                # Basic Auth 사용
                from aiohttp import BasicAuth
                auth = BasicAuth(self.auth_email, self.auth_token)
                
                # 페이지 메타데이터 및 본문 조회
                async with session.get(
                    api_url,
                    auth=auth,
                    params={"body-format": "storage"}
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"❌ API Error ({response.status}): {error_text}")
                        return None
                    
                    data = await response.json()
                    
                    # 본문 내용 추출
                    content_html = data.get("body", {}).get("storage", {}).get("value", "")
                    
                    # HTML을 텍스트로 변환
                    content_text = self._html_to_text(content_html)
                    
                    # Space 정보 추출
                    space_key = data.get("spaceId", "")
                    
                    return {
                        "title": data.get("title", "Untitled"),
                        "content": content_text,
                        "url": f"{base_url}/wiki/pages/{page_id}",
                        "last_updated": data.get("version", {}).get("createdAt", "Unknown"),
                        "page_id": page_id
                    }
        
        except Exception as e:
            print(f"❌ REST API Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def _html_to_text(self, html: str) -> str:
        """HTML을 텍스트로 변환 (더 나은 변환)"""
        try:
            from bs4 import BeautifulSoup
            
            # BeautifulSoup으로 HTML 파싱
            soup = BeautifulSoup(html, 'html.parser')
            
            # 텍스트 추출
            text = soup.get_text(separator='\n', strip=True)
            
            # 연속된 빈 줄 제거
            lines = [line.strip() for line in text.split('\n')]
            lines = [line for line in lines if line]
            
            return '\n\n'.join(lines)
        
        except Exception as e:
            print(f"⚠️  HTML to text conversion failed: {str(e)}")
            # 폴백: 간단한 태그 제거
            import re
            text = re.sub(r'<[^>]+>', '', html)
            text = text.replace('&nbsp;', ' ')
            text = text.replace('&amp;', '&')
            text = text.replace('&lt;', '<')
            text = text.replace('&gt;', '>')
            return text.strip()
    
    def clear_cache(self):
        """캐시 초기화"""
        self.page_cache.clear()
        print("🗑️ Cache cleared")
    
    # ==================== Jira API Methods ====================
    
    def extract_jira_info_from_url(self, url: str) -> Optional[Dict[str, str]]:
        """Jira URL에서 정보 추출
        
        예: https://cloud.jira.krafton.com/jira/software/c/projects/KF/boards/2002?sprint=7730
        → {"type": "sprint", "sprint_id": "7730", "project_key": "KF", "board_id": "2002"}
        
        예: https://cloud.jira.krafton.com/browse/KF-123
        → {"type": "issue", "issue_key": "KF-123"}
        """
        # Sprint URL 패턴 (board ID 포함)
        sprint_pattern = r'/projects/([A-Z]+)/boards/(\d+)\?sprint=(\d+)'
        sprint_match = re.search(sprint_pattern, url)
        if sprint_match:
            project_key = sprint_match.group(1)
            board_id = sprint_match.group(2)
            sprint_id = sprint_match.group(3)
            return {
                "type": "sprint",
                "project_key": project_key,
                "board_id": board_id,
                "sprint_id": sprint_id
            }
        
        # Epic URL 패턴
        epic_pattern = r'/browse/([A-Z]+-\d+)'
        epic_match = re.search(epic_pattern, url)
        if epic_match:
            issue_key = epic_match.group(1)
            return {
                "type": "issue",
                "issue_key": issue_key
            }
        
        return None
    
    async def get_jira_base_url(self, url: str) -> str:
        """Jira URL에서 base URL 추출
        
        예: https://cloud.jira.krafton.com/jira/... → https://cloud.jira.krafton.com
        """
        pattern = r'(https://[^/]+)'
        match = re.search(pattern, url)
        if match:
            return match.group(1)
        return url
    
    async def get_sprint_issues(self, base_url: str, sprint_id: str, project_key: str = None, board_id: str = None) -> List[Dict[str, Any]]:
        """스프린트의 모든 이슈 가져오기
        
        Args:
            base_url: Jira base URL
            sprint_id: Sprint ID
            project_key: 프로젝트 키 (옵션)
            board_id: Board ID (있으면 Agile API 사용)
            
        Returns:
            이슈 리스트 (에픽 및 하위 이슈들)
        """
        if not self.auth_token or not self.auth_email:
            print("❌ Atlassian credentials not set")
            return []
        
        try:
            import aiohttp
            from aiohttp import BasicAuth
            
            auth = BasicAuth(self.auth_email, self.auth_token)
            
            # Board ID가 있으면 Agile API 사용 (더 확실함!)
            if board_id:
                agile_url = f"{base_url}/rest/agile/1.0/board/{board_id}/sprint/{sprint_id}/issue"
                
                params = {
                    "maxResults": 100,
                    "fields": "summary,description,issuetype,status,priority,assignee,reporter,created,updated,comment,parent,subtasks,issuelinks"
                }
                
                async with aiohttp.ClientSession() as session:
                    print(f"🔍 Fetching issues from board {board_id}, sprint {sprint_id} (Agile API)...")
                    print(f"   URL: {agile_url}")
                    
                    async with session.get(
                        agile_url,
                        auth=auth,
                        params=params
                    ) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            print(f"   ❌ Agile API Failed ({response.status}): {error_text[:200]}")
                            print(f"   🔄 Falling back to JQL search...")
                        else:
                            data = await response.json()
                            issues = data.get("issues", [])
                            total = data.get("total", len(issues))
                            
                            print(f"   ✅ Found {len(issues)} issues (total: {total}) via Agile API")
                            
                            if len(issues) > 0:
                                # 이슈 정보 추출 및 계층 구조 생성
                                return await self._build_issue_hierarchy(issues, base_url)
            
            # Agile API 실패 또는 board_id 없음 → JQL 검색으로 폴백
            search_url = f"{base_url}/rest/api/3/search/jql"
            
            # JQL: 스프린트에 속한 모든 이슈
            # 여러 변형 시도
            jql_queries = []
            
            # 변형 1: 소문자 sprint
            if project_key:
                jql_queries.append(f"sprint = {sprint_id} AND project = {project_key}")
            else:
                jql_queries.append(f"sprint = {sprint_id}")
            
            # 변형 2: 대문자 Sprint
            if project_key:
                jql_queries.append(f"Sprint = {sprint_id} AND project = {project_key}")
            else:
                jql_queries.append(f"Sprint = {sprint_id}")
            
            # 변형 3: Sprint in
            if project_key:
                jql_queries.append(f"Sprint in ({sprint_id}) AND project = {project_key}")
            else:
                jql_queries.append(f"Sprint in ({sprint_id})")
            
            all_issues = []
            
            for jql in jql_queries:
                # POST 방식으로 body에 JQL 전달
                request_body = {
                    "jql": jql,
                    "maxResults": 100,
                    "fields": ["summary", "description", "issuetype", "status", "priority", 
                              "assignee", "reporter", "created", "updated", "comment", 
                              "parent", "subtasks", "issuelinks"]
                }
                
                auth = BasicAuth(self.auth_email, self.auth_token)
                
                async with aiohttp.ClientSession() as session:
                    print(f"🔍 Trying JQL: {jql}")
                    
                    async with session.post(
                        search_url,
                        auth=auth,
                        json=request_body,
                        headers={"Content-Type": "application/json"}
                    ) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            print(f"   ❌ Failed ({response.status}): {error_text[:100]}")
                            continue
                        
                        data = await response.json()
                        issues = data.get("issues", [])
                        total = data.get("total", 0)
                        
                        print(f"   ✅ Found {len(issues)} issues (total: {total})")
                        
                        if len(issues) > 0:
                            # 성공! 이 JQL을 사용
                            print(f"✅ SUCCESS with JQL: {jql}")
                            all_issues = issues
                            break
            
            if len(all_issues) == 0:
                print(f"⚠️ No issues found with any JQL variant for sprint {sprint_id}")
                return []
            
            # 이슈 정보 추출 및 계층 구조 생성
            return await self._build_issue_hierarchy(all_issues, base_url)
        
        except Exception as e:
            print(f"❌ Failed to fetch sprint issues: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    async def get_epic_issues(self, base_url: str, epic_key: str) -> List[Dict[str, Any]]:
        """에픽과 그 하위 이슈들 가져오기
        
        Args:
            base_url: Jira base URL
            epic_key: Epic 키 (예: KF-123)
            
        Returns:
            에픽과 하위 이슈 리스트
        """
        if not self.auth_token or not self.auth_email:
            print("❌ Atlassian credentials not set")
            return []
        
        try:
            import aiohttp
            from aiohttp import BasicAuth
            
            # 1. 에픽 정보 먼저 가져오기
            epic = await self._get_issue(base_url, epic_key)
            if not epic:
                print(f"❌ Epic {epic_key} not found")
                return []
            
            # 2. 에픽의 하위 이슈들 검색
            search_url = f"{base_url}/rest/api/3/search/jql"
            
            # JQL: 에픽에 속한 모든 이슈
            jql = f'"Epic Link" = {epic_key}'
            
            params = {
                "jql": jql,
                "maxResults": 100,
                "fields": "summary,description,issuetype,status,priority,assignee,reporter,created,updated,comment,parent,subtasks,issuelinks"
            }
            
            auth = BasicAuth(self.auth_email, self.auth_token)
            
            async with aiohttp.ClientSession() as session:
                print(f"🔍 Fetching issues for epic {epic_key}...")
                
                async with session.get(
                    search_url,
                    auth=auth,
                    params=params
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"❌ Jira API Error ({response.status}): {error_text}")
                        return [epic]  # 에픽만이라도 반환
                    
                    data = await response.json()
                    child_issues = data.get("issues", [])
                    
                    print(f"✅ Found {len(child_issues)} child issues for epic {epic_key}")
                    
                    # 에픽을 포함한 전체 이슈 리스트
                    all_issues = [epic] + child_issues
                    
                    # 계층 구조 생성
                    return await self._build_issue_hierarchy(all_issues, base_url)
        
        except Exception as e:
            print(f"❌ Failed to fetch epic issues: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    async def _get_issue(self, base_url: str, issue_key: str) -> Optional[Dict[str, Any]]:
        """단일 이슈 조회
        
        Args:
            base_url: Jira base URL
            issue_key: 이슈 키 (예: KF-123)
            
        Returns:
            이슈 정보 (raw format from Jira API)
        """
        if not self.auth_token or not self.auth_email:
            return None
        
        try:
            import aiohttp
            from aiohttp import BasicAuth
            
            issue_url = f"{base_url}/rest/api/3/issue/{issue_key}"
            
            params = {
                "fields": "summary,description,issuetype,status,priority,assignee,reporter,created,updated,comment,parent,subtasks,issuelinks"
            }
            
            auth = BasicAuth(self.auth_email, self.auth_token)
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    issue_url,
                    auth=auth,
                    params=params
                ) as response:
                    if response.status != 200:
                        return None
                    
                    return await response.json()
        
        except Exception as e:
            print(f"❌ Failed to fetch issue {issue_key}: {str(e)}")
            return None
    
    async def _build_issue_hierarchy(self, issues: List[Dict], base_url: str) -> List[Dict[str, Any]]:
        """이슈들을 계층 구조로 정리
        
        Args:
            issues: Jira API에서 받은 이슈 리스트 (raw format)
            base_url: Jira base URL
            
        Returns:
            계층 구조로 정리된 이슈 리스트
            [
                {
                    "key": "KF-123",
                    "type": "Epic",
                    "title": "API 개발",
                    "description": "...",
                    "url": "...",
                    "status": "In Progress",
                    "priority": "High",
                    "assignee": "John Doe",
                    "comments": [...],
                    "children": [
                        {
                            "key": "KF-124",
                            "type": "Story",
                            "title": "User API",
                            "children": [...]
                        }
                    ]
                }
            ]
        """
        # 이슈를 키로 매핑
        issue_map = {}
        for issue in issues:
            issue_key = issue.get("key")
            fields = issue.get("fields", {})
            
            # 댓글 추출
            comments = []
            comment_data = fields.get("comment", {})
            if comment_data:
                for comment in comment_data.get("comments", []):
                    author_name = comment.get("author", {}).get("displayName", "Unknown")
                    body = comment.get("body", "")
                    created = comment.get("created", "")
                    comments.append({
                        "author": author_name,
                        "body": body,
                        "created": created
                    })
            
            issue_info = {
                "key": issue_key,
                "type": fields.get("issuetype", {}).get("name", "Unknown"),
                "title": fields.get("summary", "Untitled"),
                "description": fields.get("description", "") or "",
                "url": f"{base_url}/browse/{issue_key}",
                "status": fields.get("status", {}).get("name", "Unknown"),
                "priority": fields.get("priority", {}).get("name", "Unknown") if fields.get("priority") else "None",
                "assignee": fields.get("assignee", {}).get("displayName", "Unassigned") if fields.get("assignee") else "Unassigned",
                "reporter": fields.get("reporter", {}).get("displayName", "Unknown") if fields.get("reporter") else "Unknown",
                "created": fields.get("created", ""),
                "updated": fields.get("updated", ""),
                "comments": comments,
                "children": [],
                "parent_key": fields.get("parent", {}).get("key") if fields.get("parent") else None,
                "depth": 0
            }
            
            issue_map[issue_key] = issue_info
        
        # 자식 이슈들을 부모에게 연결
        root_issues = []
        for issue_key, issue_info in issue_map.items():
            parent_key = issue_info.get("parent_key")
            if parent_key and parent_key in issue_map:
                # 부모가 있으면 부모의 children에 추가
                issue_map[parent_key]["children"].append(issue_info)
            else:
                # 부모가 없으면 루트 이슈
                root_issues.append(issue_info)
        
        # Depth 계산 (재귀적으로)
        def calculate_depth(issue, current_depth=0):
            issue["depth"] = current_depth
            for child in issue.get("children", []):
                calculate_depth(child, current_depth + 1)
        
        for root in root_issues:
            calculate_depth(root)
        
        # Subtask도 처리 (일부 이슈는 subtasks 필드에 있을 수 있음)
        for issue in issues:
            issue_key = issue.get("key")
            fields = issue.get("fields", {})
            subtasks = fields.get("subtasks", [])
            
            if subtasks and issue_key in issue_map:
                for subtask_ref in subtasks:
                    subtask_key = subtask_ref.get("key")
                    # Subtask 정보 가져오기
                    if subtask_key and subtask_key not in issue_map:
                        # 이미 issue_map에 없다면 API로 가져와야 함
                        # 여기서는 일단 스킵 (이미 검색 결과에 포함되어 있을 가능성이 높음)
                        pass
        
        print(f"📊 Built hierarchy: {len(root_issues)} root issues, {len(issue_map)} total issues")
        
        return root_issues

