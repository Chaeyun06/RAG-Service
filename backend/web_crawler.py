"""
웹 크롤링 유틸리티
공식문서, 기술 블로그, 일반 웹페이지를 크롤링하여 텍스트를 추출합니다.
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional, Set
from urllib.parse import urljoin, urlparse
import time
from datetime import datetime


class WebCrawler:
    """웹 페이지 크롤러"""
    
    def __init__(self, max_pages: int = 50, delay: float = 0.5):
        """
        Args:
            max_pages: 최대 크롤링할 페이지 수
            delay: 각 요청 사이의 대기 시간 (초)
        """
        self.max_pages = max_pages
        self.delay = delay
        self.visited_urls: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def crawl_single_page(self, url: str) -> Optional[Dict[str, str]]:
        """
        단일 페이지 크롤링
        
        Args:
            url: 크롤링할 URL
            
        Returns:
            {'title': str, 'content': str, 'url': str} 또는 None
        """
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 불필요한 태그 제거
            for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
                tag.decompose()
            
            # 제목 추출
            title = self._extract_title(soup, url)
            
            # 본문 추출
            content = self._extract_content(soup)
            
            if not content or len(content.strip()) < 100:
                print(f"⚠️ 콘텐츠가 너무 짧음: {url}")
                return None
            
            return {
                'title': title,
                'content': content,
                'url': url,
                'crawled_at': datetime.now().isoformat()
            }
            
        except requests.exceptions.RequestException as e:
            print(f"❌ 크롤링 실패 ({url}): {e}")
            return None
        except Exception as e:
            print(f"❌ 파싱 실패 ({url}): {e}")
            return None
    
    def _extract_title(self, soup: BeautifulSoup, url: str) -> str:
        """페이지 제목 추출"""
        # <h1> 태그 우선
        h1 = soup.find('h1')
        if h1:
            return h1.get_text().strip()
        
        # <title> 태그
        title = soup.find('title')
        if title:
            return title.get_text().strip()
        
        # URL에서 추출
        return urlparse(url).path.split('/')[-1] or 'Untitled'
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """페이지 본문 추출"""
        # 주요 콘텐츠 영역 찾기
        main_content = None
        
        # 일반적인 메인 콘텐츠 선택자들
        selectors = [
            'main',
            'article',
            '[role="main"]',
            '.main-content',
            '.content',
            '.documentation',
            '.docs-content',
            '#content',
            '#main-content',
        ]
        
        for selector in selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        # 메인 콘텐츠를 찾지 못했으면 body 전체 사용
        if not main_content:
            main_content = soup.find('body')
        
        if not main_content:
            return ""
        
        # 텍스트 추출 및 정리
        text = main_content.get_text(separator='\n', strip=True)
        
        # 연속된 빈 줄 제거
        lines = [line.strip() for line in text.split('\n')]
        lines = [line for line in lines if line]
        
        return '\n\n'.join(lines)
    
    def crawl_with_depth(self, start_url: str, max_depth: int = 1, 
                         same_domain_only: bool = True,
                         keyword_filter: Optional[str] = None) -> List[Dict[str, str]]:
        """
        깊이 우선 크롤링
        
        Args:
            start_url: 시작 URL
            max_depth: 최대 크롤링 깊이 (0: 현재 페이지만, 1: 현재+링크된 페이지)
            same_domain_only: 같은 도메인만 크롤링할지 여부
            keyword_filter: 키워드 필터 (URL이나 제목에 키워드가 포함된 페이지만 크롤링)
            
        Returns:
            크롤링된 페이지 정보 리스트
        """
        results = []
        to_visit = [(start_url, 0)]  # (url, depth)
        start_domain = urlparse(start_url).netloc
        
        while to_visit and len(results) < self.max_pages:
            current_url, depth = to_visit.pop(0)
            
            # 이미 방문한 URL은 스킵
            if current_url in self.visited_urls:
                continue
            
            # 키워드 필터링
            if keyword_filter and keyword_filter.lower() not in current_url.lower():
                # URL에 키워드가 없으면 일단 크롤링해서 제목 확인
                pass
            
            print(f"🔍 크롤링 중: {current_url} (깊이: {depth})")
            
            page_data = self.crawl_single_page(current_url)
            
            if page_data:
                # 키워드 필터링 (제목에도 적용)
                if keyword_filter:
                    keyword_lower = keyword_filter.lower()
                    if keyword_lower not in page_data['title'].lower() and \
                       keyword_lower not in page_data['url'].lower():
                        print(f"⏭️  키워드 '{keyword_filter}' 불일치, 스킵")
                        self.visited_urls.add(current_url)
                        continue
                
                results.append(page_data)
                print(f"✅ 크롤링 성공: {page_data['title']}")
                
                # 더 깊이 크롤링해야 하는 경우, 링크 추출
                if depth < max_depth:
                    links = self._extract_links(current_url, page_data.get('content', ''))
                    for link in links:
                        link_domain = urlparse(link).netloc
                        
                        # 같은 도메인만 크롤링 옵션
                        if same_domain_only and link_domain != start_domain:
                            continue
                        
                        if link not in self.visited_urls:
                            to_visit.append((link, depth + 1))
            
            self.visited_urls.add(current_url)
            
            # Rate limiting
            time.sleep(self.delay)
        
        return results
    
    def _extract_links(self, base_url: str, html_content: str) -> List[str]:
        """HTML에서 링크 추출"""
        try:
            response = self.session.get(base_url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            links = []
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href']
                
                # 상대 URL을 절대 URL로 변환
                full_url = urljoin(base_url, href)
                
                # 유효한 HTTP/HTTPS URL만 추가
                if full_url.startswith(('http://', 'https://')):
                    # 앵커, 파일 다운로드 등 제외
                    if '#' not in full_url.split('/')[-1] and \
                       not full_url.endswith(('.pdf', '.zip', '.jpg', '.png', '.gif')):
                        links.append(full_url)
            
            return list(set(links))  # 중복 제거
            
        except Exception as e:
            print(f"⚠️ 링크 추출 실패: {e}")
            return []
    
    def crawl_sitemap(self, sitemap_url: str, keyword_filter: Optional[str] = None) -> List[Dict[str, str]]:
        """
        사이트맵을 이용한 크롤링
        
        Args:
            sitemap_url: sitemap.xml URL
            keyword_filter: 키워드 필터
            
        Returns:
            크롤링된 페이지 정보 리스트
        """
        try:
            response = self.session.get(sitemap_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'xml')
            urls = [loc.text for loc in soup.find_all('loc')]
            
            # 키워드 필터링
            if keyword_filter:
                urls = [url for url in urls if keyword_filter.lower() in url.lower()]
            
            # 최대 페이지 수 제한
            urls = urls[:self.max_pages]
            
            results = []
            for url in urls:
                print(f"🔍 사이트맵에서 크롤링 중: {url}")
                page_data = self.crawl_single_page(url)
                if page_data:
                    results.append(page_data)
                    print(f"✅ 크롤링 성공: {page_data['title']}")
                
                time.sleep(self.delay)
            
            return results
            
        except Exception as e:
            print(f"❌ 사이트맵 크롤링 실패: {e}")
            return []


def crawl_documentation(
    url: str,
    crawl_depth: str = "current",
    keyword: Optional[str] = None,
    max_pages: int = 50
) -> List[Dict[str, str]]:
    """
    공식문서 또는 웹페이지 크롤링
    
    Args:
        url: 시작 URL (사이트맵 URL 또는 페이지 URL)
        crawl_depth: "current" (현재 페이지만) 또는 "deep" (링크된 페이지도)
        keyword: 검색 키워드 (옵션)
        max_pages: 최대 크롤링 페이지 수
        
    Returns:
        크롤링된 페이지 정보 리스트
    """
    crawler = WebCrawler(max_pages=max_pages, delay=0.5)
    
    # 사이트맵인지 확인
    if 'sitemap' in url.lower() and url.endswith('.xml'):
        print("📋 사이트맵 모드로 크롤링 시작")
        return crawler.crawl_sitemap(url, keyword_filter=keyword)
    
    # 일반 페이지 크롤링
    depth = 0 if crawl_depth == "current" else 2
    print(f"🌐 웹 크롤링 시작 (깊이: {depth}, 키워드: {keyword or '없음'})")
    
    return crawler.crawl_with_depth(
        start_url=url,
        max_depth=depth,
        same_domain_only=True,
        keyword_filter=keyword
    )

