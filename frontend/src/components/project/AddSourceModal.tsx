import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  X,
  Globe,
  MessageSquare,
  FileText,
  Upload,
  Check,
  Loader2,
  Wifi,
  Ticket,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { cn } from "@/lib/utils";
import { useAuth } from "@/contexts/AuthContext";

const API_BASE_URL = "http://localhost:8000";

interface AddSourceModalProps {
  isOpen: boolean;
  onClose: () => void;
  projectId?: string;
  onAdd: (source: {
    type: "wiki" | "slack" | "file" | "web" | "jira";
    title: string;
    url?: string;
  }) => void;
  onWikiAdded?: (source: {
    id: string;
    type: "wiki" | "slack" | "web" | "jira";
    title: string;
    url: string;
    status: string;
    chunks_added: number;
  }) => void;
}

export function AddSourceModal({
  isOpen,
  onClose,
  projectId,
  onAdd,
  onWikiAdded,
}: AddSourceModalProps) {
  const { token } = useAuth();
  const [activeTab, setActiveTab] = useState("wiki");
  const [wikiUrl, setWikiUrl] = useState("");
  const [wikiKeyword, setWikiKeyword] = useState("");
  const [wikiMaxPages, setWikiMaxPages] = useState("10");
  const [slackChannel, setSlackChannel] = useState("");
  const [slackTitle, setSlackTitle] = useState("");
  const [slackDateRange, setSlackDateRange] = useState("30");
  const [autoSync, setAutoSync] = useState(true);
  const [syncFrequency, setSyncFrequency] = useState("daily");
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStatus, setProcessingStatus] = useState<string>("");
  
  // Web crawler states
  const [webUrl, setWebUrl] = useState("");
  const [webCrawlDepth, setWebCrawlDepth] = useState("current");
  const [webKeyword, setWebKeyword] = useState("");
  const [webMaxPages, setWebMaxPages] = useState("50");
  
  // Jira states
  const [jiraUrl, setJiraUrl] = useState("");
  const [jiraProjectKey, setJiraProjectKey] = useState("");
  const [jiraSprintId, setJiraSprintId] = useState("");
  const [jiraEpicKey, setJiraEpicKey] = useState("");

  // 디버그 로그
  console.log("AddSourceModal - isOpen:", isOpen, "projectId:", projectId);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const files = Array.from(e.dataTransfer.files);
    setUploadedFiles((prev) => [...prev, ...files]);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      setUploadedFiles((prev) => [...prev, ...files]);
    }
  };

  const handleSubmit = async () => {
    // Wiki 탭: URL 또는 Keyword 중 하나는 있어야 함
    if (activeTab === "wiki" && (wikiUrl || wikiKeyword)) {
      // projectId 체크
      if (!projectId) {
        setProcessingStatus(
          "❌ 프로젝트 ID가 없습니다. 페이지를 새로고침해주세요."
        );
        return;
      }

      // Wiki 검색 및 임베딩 API 호출
      setIsProcessing(true);
      
      // 모드 결정
      let mode = "";
      if (wikiKeyword && !wikiUrl) {
        mode = "전체 검색";
        setProcessingStatus("Krafton Wiki 전체에서 검색 중...");
      } else if (wikiUrl && !wikiKeyword) {
        mode = "단일 페이지";
        setProcessingStatus("페이지 크롤링 중...");
      } else {
        mode = "하위 검색";
        setProcessingStatus("하위 페이지 검색 중...");
      }

      try {
        const apiUrl = `${API_BASE_URL}/api/projects/${projectId}/sources/wiki`;
        console.log("🔗 Wiki API URL:", apiUrl);
        console.log("📝 Mode:", mode);
        console.log("📝 Request body:", {
          url: wikiUrl || null,
          keyword: wikiKeyword || null,
          max_pages: parseInt(wikiMaxPages),
        });

        const response = await fetch(apiUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            url: wikiUrl || null,
            keyword: wikiKeyword || null,
            max_pages: parseInt(wikiMaxPages),
          }),
        });

        const data = await response.json();

        if (response.ok && data.status === "success") {
          // 타이틀 생성
          let displayTitle = "";
          if (wikiKeyword && !wikiUrl) {
            displayTitle = `Wiki 검색: ${wikiKeyword} (${data.titles.length}개 페이지)`;
          } else if (wikiUrl && !wikiKeyword) {
            displayTitle = data.titles[0] || "Wiki 페이지";
          } else {
            displayTitle = `${wikiKeyword} - 하위 검색 (${data.titles.length}개)`;
          }
          
          setProcessingStatus(
            `✅ ${data.pages_found}개 페이지 발견, ${data.titles.length}개 추가 완료! (${data.chunks_added}개 청크)`
          );

          // 부모 컴포넌트에 알림
          if (onWikiAdded) {
            onWikiAdded({
              id: data.source_id,
              type: "wiki",
              title: displayTitle,
              url: wikiUrl || "https://krafton.atlassian.net/wiki/home",
              status: "ready",
              chunks_added: data.chunks_added,
            });
          }

          // 1.5초 후 닫기
          setTimeout(() => {
            resetForm();
            onClose();
          }, 1500);
        } else {
          setProcessingStatus(
            `❌ 오류: ${data.message || data.detail || "알 수 없는 오류"}`
          );
          setTimeout(() => {
            setIsProcessing(false);
            setProcessingStatus("");
          }, 3000);
        }
      } catch (error) {
        console.error("Error adding wiki source:", error);
        setProcessingStatus(
          "❌ 서버 연결 오류. 백엔드가 실행 중인지 확인하세요."
        );
        setTimeout(() => {
          setIsProcessing(false);
          setProcessingStatus("");
        }, 3000);
      }
    } else if (activeTab === "slack" && slackChannel) {
      // projectId 체크
      if (!projectId) {
        setProcessingStatus(
          "❌ 프로젝트 ID가 없습니다. 페이지를 새로고침해주세요."
        );
        return;
      }

      // Slack 채널 임베딩 API 호출
      setIsProcessing(true);
      setProcessingStatus("Slack 채널 메시지 가져오는 중...");

      try {
        const apiUrl = `${API_BASE_URL}/api/projects/${projectId}/sources/slack`;
        console.log("🔗 Slack Embed API URL:", apiUrl);
        console.log("📝 Project ID:", projectId);
        console.log("📝 Request body:", {
          channel_name: slackChannel,
          days: parseInt(slackDateRange),
        });

        const response = await fetch(apiUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
        body: JSON.stringify({
          channel_name: slackChannel,
          days: parseInt(slackDateRange),
          custom_title: slackTitle.trim() || undefined,
        }),
        });

        const data = await response.json();

        if (response.ok && data.status === "success") {
          setProcessingStatus(
            `✅ "${data.title}" 임베딩 완료! (${data.messages_count}개 메시지, ${data.chunks_added}개 청크)`
          );

          // 부모 컴포넌트에 알림
          if (onWikiAdded) {
            onWikiAdded({
              id: data.source_id,
              type: "slack",
              title: data.title,
              url: `slack://channel/${slackChannel}`,
              status: "ready",
              chunks_added: data.chunks_added,
            });
          }

          // 1.5초 후 닫기
          setTimeout(() => {
            resetForm();
            onClose();
          }, 1500);
        } else {
          setProcessingStatus(
            `❌ 오류: ${data.message || data.detail || "알 수 없는 오류"}`
          );
          setTimeout(() => {
            setIsProcessing(false);
            setProcessingStatus("");
          }, 3000);
        }
      } catch (error) {
        console.error("Error adding Slack source:", error);
        setProcessingStatus(
          "❌ 서버 연결 오류. 백엔드가 실행 중인지 확인하세요."
        );
        setTimeout(() => {
          setIsProcessing(false);
          setProcessingStatus("");
        }, 3000);
      }
    } else if (activeTab === "web" && webUrl) {
      // projectId 체크
      if (!projectId) {
        setProcessingStatus(
          "❌ 프로젝트 ID가 없습니다. 페이지를 새로고침해주세요."
        );
        return;
      }

      // Web 크롤링 API 호출
      setIsProcessing(true);
      setProcessingStatus("웹 페이지 크롤링 중...");

      try {
        const apiUrl = `${API_BASE_URL}/api/projects/${projectId}/sources/web`;
        console.log("🔗 Web Crawl API URL:", apiUrl);
        console.log("📝 Project ID:", projectId);
        console.log("📝 Request body:", {
          url: webUrl,
          crawl_depth: webCrawlDepth,
          keyword: webKeyword || undefined,
          max_pages: parseInt(webMaxPages),
        });

        const response = await fetch(apiUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            url: webUrl,
            crawl_depth: webCrawlDepth,
            keyword: webKeyword || undefined,
            max_pages: parseInt(webMaxPages),
          }),
        });

        const data = await response.json();

        if (response.ok && data.status === "success") {
          setProcessingStatus(
            `✅ "${data.title}" 임베딩 완료! (${data.pages_crawled}개 페이지, ${data.chunks_added}개 청크)`
          );

          // 부모 컴포넌트에 알림
          if (onWikiAdded) {
            onWikiAdded({
              id: data.source_id,
              type: "web",
              title: data.title,
              url: webUrl,
              status: "ready",
              chunks_added: data.chunks_added,
            });
          }

          // 1.5초 후 닫기
          setTimeout(() => {
            resetForm();
            onClose();
          }, 1500);
        } else {
          setProcessingStatus(
            `❌ 오류: ${data.message || data.detail || "알 수 없는 오류"}`
          );
          setTimeout(() => {
            setIsProcessing(false);
            setProcessingStatus("");
          }, 3000);
        }
      } catch (error) {
        console.error("Error adding web source:", error);
        setProcessingStatus(
          "❌ 서버 연결 오류. 백엔드가 실행 중인지 확인하세요."
        );
        setTimeout(() => {
          setIsProcessing(false);
          setProcessingStatus("");
        }, 3000);
      }
    } else if (activeTab === "jira" && (jiraUrl || jiraSprintId || jiraEpicKey)) {
      // projectId 체크
      if (!projectId) {
        setProcessingStatus(
          "❌ 프로젝트 ID가 없습니다. 페이지를 새로고침해주세요."
        );
        return;
      }

      // Jira 이슈 가져오기 API 호출
      setIsProcessing(true);
      setProcessingStatus("Jira 이슈 가져오는 중...");

      try {
        const apiUrl = `${API_BASE_URL}/api/projects/${projectId}/sources/jira`;
        console.log("🔗 Jira Embed API URL:", apiUrl);
        console.log("📝 Project ID:", projectId);
        console.log("📝 Request body:", {
          url: jiraUrl || undefined,
          project_key: jiraProjectKey || undefined,
          sprint_id: jiraSprintId || undefined,
          epic_key: jiraEpicKey || undefined,
        });

        const response = await fetch(apiUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            url: jiraUrl || undefined,
            project_key: jiraProjectKey || undefined,
            sprint_id: jiraSprintId || undefined,
            epic_key: jiraEpicKey || undefined,
          }),
        });

        const data = await response.json();

        if (response.ok && data.status === "success") {
          setProcessingStatus(
            `✅ "${data.title}" 임베딩 완료! (${data.issues_count}개 이슈, ${data.chunks_added}개 청크)`
          );

          // 부모 컴포넌트에 알림
          if (onWikiAdded) {
            onWikiAdded({
              id: data.source_id,
              type: "jira",
              title: data.title,
              url: jiraUrl || `jira://${jiraSprintId || jiraEpicKey}`,
              status: "ready",
              chunks_added: data.chunks_added,
            });
          }

          // 1.5초 후 닫기
          setTimeout(() => {
            resetForm();
            onClose();
          }, 1500);
        } else {
          setProcessingStatus(
            `❌ 오류: ${data.message || data.detail || "알 수 없는 오류"}`
          );
          setTimeout(() => {
            setIsProcessing(false);
            setProcessingStatus("");
          }, 3000);
        }
      } catch (error) {
        console.error("Error adding Jira source:", error);
        setProcessingStatus(
          "❌ 서버 연결 오류. 백엔드가 실행 중인지 확인하세요."
        );
        setTimeout(() => {
          setIsProcessing(false);
          setProcessingStatus("");
        }, 3000);
      }
    } else if (activeTab === "file" && uploadedFiles.length > 0) {
      uploadedFiles.forEach((file) => {
        onAdd({ type: "file", title: file.name });
      });
      resetForm();
      onClose();
    }
  };

  const resetForm = () => {
    setWikiUrl("");
    setWikiKeyword("");
    setWikiMaxPages("10");
    setSlackChannel("");
    setSlackTitle("");
    setUploadedFiles([]);
    setIsProcessing(false);
    setProcessingStatus("");
    setWebUrl("");
    setWebCrawlDepth("current");
    setWebKeyword("");
    setWebMaxPages("50");
    setJiraUrl("");
    setJiraProjectKey("");
    setJiraSprintId("");
    setJiraEpicKey("");
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm"
            onClick={onClose}
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4"
          >
            <div className="glass-card w-full max-w-xl border-2 border-primary/20 shadow-2xl max-h-[90vh] flex flex-col">
              <div className="flex items-center justify-between p-6 pb-4 flex-shrink-0">
                <h2 className="text-lg font-semibold">Add Data Source</h2>
                <Button variant="ghost" size="icon" onClick={onClose}>
                  <X className="h-5 w-5" />
                </Button>
              </div>

              <div className="overflow-y-auto px-6 pb-6 flex-1">
                <Tabs value={activeTab} onValueChange={setActiveTab}>
                <TabsList className="grid w-full grid-cols-5 mb-6">
                  <TabsTrigger value="wiki" className="gap-2">
                    <Globe className="h-4 w-4" />
                    Wiki
                  </TabsTrigger>
                  <TabsTrigger value="slack" className="gap-2">
                    <MessageSquare className="h-4 w-4" />
                    Slack
                  </TabsTrigger>
                  <TabsTrigger value="jira" className="gap-2">
                    <Ticket className="h-4 w-4" />
                    Jira
                  </TabsTrigger>
                  <TabsTrigger value="web" className="gap-2">
                    <Wifi className="h-4 w-4" />
                    Web
                  </TabsTrigger>
                  <TabsTrigger value="file" className="gap-2">
                    <FileText className="h-4 w-4" />
                    Files
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="wiki" className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="wiki-keyword">Search Keyword (Optional)</Label>
                    <Input
                      id="wiki-keyword"
                      value={wikiKeyword}
                      onChange={(e) => setWikiKeyword(e.target.value)}
                      placeholder="예: discourse, inzoi forum"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      비워두면 URL 페이지만 크롤링합니다
                    </p>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="wiki-url">Wiki Page URL (Optional)</Label>
                    <Input
                      id="wiki-url"
                      value={wikiUrl}
                      onChange={(e) => setWikiUrl(e.target.value)}
                      placeholder="https://krafton.atlassian.net/wiki/spaces/..."
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      비워두면 krafton.atlassian.net 전체에서 검색합니다
                    </p>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="wiki-max-pages">Max Pages</Label>
                    <Input
                      id="wiki-max-pages"
                      type="number"
                      value={wikiMaxPages}
                      onChange={(e) => setWikiMaxPages(e.target.value)}
                      placeholder="10"
                      min="1"
                      max="100"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      최대 추가할 페이지 수 (1-100)
                    </p>
                  </div>

                  {/* 처리 상태 표시 */}
                  {isProcessing && (
                    <div className="rounded-lg bg-muted/50 p-4 border border-border/50">
                      <div className="flex items-center gap-3">
                        {!processingStatus.startsWith("✅") &&
                          !processingStatus.startsWith("❌") && (
                            <Loader2 className="h-5 w-5 animate-spin text-primary" />
                          )}
                        <div className="flex-1">
                          <p className="text-sm font-medium">
                            {processingStatus}
                          </p>
                          {!processingStatus.startsWith("✅") &&
                            !processingStatus.startsWith("❌") && (
                              <p className="text-xs text-muted-foreground mt-1">
                                키워드로 페이지를 검색하고 임베딩을 생성하고
                                있습니다...
                              </p>
                            )}
                        </div>
                      </div>
                    </div>
                  )}
                </TabsContent>

                <TabsContent value="slack" className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="slack-channel">Channel Name or Thread URL</Label>
                    <Input
                      id="slack-channel"
                      value={slackChannel}
                      onChange={(e) => setSlackChannel(e.target.value)}
                      placeholder="general or https://workspace.slack.com/archives/C05V81NRNBC/p1764897134100659"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      채널 이름: 전체 메시지 가져옴 / 스레드 URL: 해당 스레드만 가져옴
                    </p>
                  </div>
                  
                  <div className="space-y-2">
                    <Label htmlFor="slack-title">Custom Title (Optional)</Label>
                    <Input
                      id="slack-title"
                      value={slackTitle}
                      onChange={(e) => setSlackTitle(e.target.value)}
                      placeholder="예: XE QA 팀 논의사항"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      비워두면 채널 이름 또는 첫 메시지가 자동으로 사용됩니다
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label>Date Range (채널 전체일 때만 적용)</Label>
                    <Select
                      value={slackDateRange}
                      onValueChange={setSlackDateRange}
                      disabled={isProcessing}
                    >
                      <SelectTrigger className="bg-input/50">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="7">Last 7 days</SelectItem>
                        <SelectItem value="30">Last 30 days</SelectItem>
                        <SelectItem value="90">Last 90 days</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* 처리 상태 표시 */}
                  {isProcessing && (
                    <div className="rounded-lg bg-muted/50 p-4 border border-border/50">
                      <div className="flex items-center gap-3">
                        {!processingStatus.startsWith("✅") &&
                          !processingStatus.startsWith("❌") && (
                            <Loader2 className="h-5 w-5 animate-spin text-primary" />
                          )}
                        <div className="flex-1">
                          <p className="text-sm font-medium">
                            {processingStatus}
                          </p>
                          {!processingStatus.startsWith("✅") &&
                            !processingStatus.startsWith("❌") && (
                              <p className="text-xs text-muted-foreground mt-1">
                                Slack 메시지를 분석하고 임베딩을 생성하고
                                있습니다...
                              </p>
                            )}
                        </div>
                      </div>
                    </div>
                  )}
                </TabsContent>

                <TabsContent value="jira" className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="jira-url">Jira URL (Optional)</Label>
                    <Input
                      id="jira-url"
                      value={jiraUrl}
                      onChange={(e) => setJiraUrl(e.target.value)}
                      placeholder="https://cloud.jira.krafton.com/jira/software/c/projects/KF/boards/2002?sprint=7730"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      스프린트 또는 에픽 URL을 입력하세요
                    </p>
                  </div>

                  <div className="flex items-center gap-2 my-4">
                    <div className="flex-1 border-t border-border"></div>
                    <span className="text-xs text-muted-foreground">또는</span>
                    <div className="flex-1 border-t border-border"></div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="jira-project-key">Project Key (Optional)</Label>
                    <Input
                      id="jira-project-key"
                      value={jiraProjectKey}
                      onChange={(e) => setJiraProjectKey(e.target.value)}
                      placeholder="예: KF, ENG"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      프로젝트 키 (스프린트 ID와 함께 사용)
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="jira-sprint-id">Sprint ID (Optional)</Label>
                    <Input
                      id="jira-sprint-id"
                      value={jiraSprintId}
                      onChange={(e) => setJiraSprintId(e.target.value)}
                      placeholder="예: 7730"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      스프린트 ID를 입력하세요
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="jira-epic-key">Epic Key (Optional)</Label>
                    <Input
                      id="jira-epic-key"
                      value={jiraEpicKey}
                      onChange={(e) => setJiraEpicKey(e.target.value)}
                      placeholder="예: KF-123"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      에픽 키를 입력하면 해당 에픽과 하위 이슈를 가져옵니다
                    </p>
                  </div>

                  {/* 처리 상태 표시 */}
                  {isProcessing && (
                    <div className="rounded-lg bg-muted/50 p-4 border border-border/50">
                      <div className="flex items-center gap-3">
                        {!processingStatus.startsWith("✅") &&
                          !processingStatus.startsWith("❌") && (
                            <Loader2 className="h-5 w-5 animate-spin text-primary" />
                          )}
                        <div className="flex-1">
                          <p className="text-sm font-medium">
                            {processingStatus}
                          </p>
                          {!processingStatus.startsWith("✅") &&
                            !processingStatus.startsWith("❌") && (
                              <p className="text-xs text-muted-foreground mt-1">
                                Jira 이슈를 분석하고 임베딩을 생성하고 있습니다...
                              </p>
                            )}
                        </div>
                      </div>
                    </div>
                  )}
                </TabsContent>

                <TabsContent value="web" className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="web-url">Website URL</Label>
                    <Input
                      id="web-url"
                      value={webUrl}
                      onChange={(e) => setWebUrl(e.target.value)}
                      placeholder="https://docs.example.com 또는 https://example.com/sitemap.xml"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      공식문서 URL 또는 sitemap.xml URL을 입력하세요
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label>Crawl Depth</Label>
                    <Select
                      value={webCrawlDepth}
                      onValueChange={setWebCrawlDepth}
                      disabled={isProcessing}
                    >
                      <SelectTrigger className="bg-input/50">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="current">
                          Current page only
                        </SelectItem>
                        <SelectItem value="deep">
                          Include linked pages
                        </SelectItem>
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-muted-foreground">
                      deep 모드는 링크된 페이지도 크롤링합니다 (같은 도메인만)
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="web-keyword">Keyword Filter (Optional)</Label>
                    <Input
                      id="web-keyword"
                      value={webKeyword}
                      onChange={(e) => setWebKeyword(e.target.value)}
                      placeholder="예: tutorial, guide, api"
                      className="bg-input/50"
                      disabled={isProcessing}
                    />
                    <p className="text-xs text-muted-foreground">
                      특정 키워드가 포함된 페이지만 크롤링 (URL 또는 제목에 포함)
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="web-max-pages">Max Pages</Label>
                    <Select
                      value={webMaxPages}
                      onValueChange={setWebMaxPages}
                      disabled={isProcessing}
                    >
                      <SelectTrigger className="bg-input/50">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="10">10 pages</SelectItem>
                        <SelectItem value="25">25 pages</SelectItem>
                        <SelectItem value="50">50 pages</SelectItem>
                        <SelectItem value="100">100 pages</SelectItem>
                      </SelectContent>
                    </Select>
                    <p className="text-xs text-muted-foreground">
                      크롤링할 최대 페이지 수 제한
                    </p>
                  </div>

                  {/* 처리 상태 표시 */}
                  {isProcessing && (
                    <div className="rounded-lg bg-muted/50 p-4 border border-border/50">
                      <div className="flex items-center gap-3">
                        {!processingStatus.startsWith("✅") &&
                          !processingStatus.startsWith("❌") && (
                            <Loader2 className="h-5 w-5 animate-spin text-primary" />
                          )}
                        <div className="flex-1">
                          <p className="text-sm font-medium">
                            {processingStatus}
                          </p>
                          {!processingStatus.startsWith("✅") &&
                            !processingStatus.startsWith("❌") && (
                              <p className="text-xs text-muted-foreground mt-1">
                                웹 페이지를 크롤링하고 임베딩을 생성하고 있습니다...
                              </p>
                            )}
                        </div>
                      </div>
                    </div>
                  )}
                </TabsContent>

                <TabsContent value="file" className="space-y-4">
                  <div
                    onDragOver={(e) => {
                      e.preventDefault();
                      setIsDragging(true);
                    }}
                    onDragLeave={() => setIsDragging(false)}
                    onDrop={handleDrop}
                    className={cn(
                      "relative rounded-lg border-2 border-dashed p-8 text-center transition-colors",
                      isDragging
                        ? "border-primary bg-primary/5"
                        : "border-border"
                    )}
                  >
                    <input
                      type="file"
                      multiple
                      accept=".pdf,.docx,.txt,.md,.csv"
                      onChange={handleFileSelect}
                      className="absolute inset-0 opacity-0 cursor-pointer"
                    />
                    <Upload className="h-10 w-10 mx-auto text-muted-foreground mb-3" />
                    <p className="text-sm font-medium mb-1">
                      Drop files here or click to upload
                    </p>
                    <p className="text-xs text-muted-foreground">
                      PDF, DOCX, TXT, MD, CSV (max 10MB per file)
                    </p>
                  </div>

                  {uploadedFiles.length > 0 && (
                    <div className="space-y-2">
                      {uploadedFiles.map((file, i) => (
                        <div
                          key={i}
                          className="flex items-center justify-between rounded-md bg-muted/50 px-3 py-2"
                        >
                          <div className="flex items-center gap-2">
                            <FileText className="h-4 w-4 text-primary" />
                            <span className="text-sm truncate">
                              {file.name}
                            </span>
                          </div>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-6 w-6"
                            onClick={() =>
                              setUploadedFiles((prev) =>
                                prev.filter((_, idx) => idx !== i)
                              )
                            }
                          >
                            <X className="h-3 w-3" />
                          </Button>
                        </div>
                      ))}
                    </div>
                  )}
                </TabsContent>
              </Tabs>

              <div className="mt-6 pt-4 border-t border-border/50 space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <Label>Auto-sync</Label>
                    <p className="text-xs text-muted-foreground">
                      Automatically update this source
                    </p>
                  </div>
                  <Switch checked={autoSync} onCheckedChange={setAutoSync} />
                </div>

                {autoSync && (
                  <div className="space-y-2">
                    <Label>Sync Frequency</Label>
                    <Select
                      value={syncFrequency}
                      onValueChange={setSyncFrequency}
                    >
                      <SelectTrigger className="bg-input/50">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="hourly">Hourly</SelectItem>
                        <SelectItem value="daily">Daily</SelectItem>
                        <SelectItem value="weekly">Weekly</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                )}
              </div>

              <div className="flex justify-end gap-3 mt-6">
                <Button
                  variant="ghost"
                  onClick={onClose}
                  disabled={isProcessing}
                >
                  Cancel
                </Button>
                <Button
                  variant="glow"
                  onClick={handleSubmit}
                  disabled={
                    isProcessing ||
                    (activeTab === "wiki" && !wikiUrl && !wikiKeyword) ||
                    (activeTab === "slack" && !slackChannel) ||
                    (activeTab === "jira" && !jiraUrl && !jiraSprintId && !jiraEpicKey) ||
                    (activeTab === "web" && !webUrl) ||
                    (activeTab === "file" && uploadedFiles.length === 0)
                  }
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-1.5 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Check className="h-4 w-4 mr-1.5" />
                      Add & Process
                    </>
                  )}
                </Button>
              </div>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
