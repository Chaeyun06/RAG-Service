import { useState, useEffect, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  Settings,
  Users,
  Loader2,
  Check,
  X,
  Pencil,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { HierarchicalDataSourcesSidebar } from "@/components/project/HierarchicalDataSourcesSidebar";
import { SourceSettings } from "@/components/project/SourceSettingsModal";
import { ChatInterface, Message } from "@/components/project/ChatInterface";
import {
  SourcesPanel,
  SourceCitation,
  FullSourceContent,
} from "@/components/project/SourcesPanel";
import { AddSourceModal } from "@/components/project/AddSourceModal";
import { TeamManagementPanel } from "@/components/project/TeamManagementPanel";
import { Button } from "@/components/ui/button";
import {
  ResizablePanelGroup,
  ResizablePanel,
  ResizableHandle,
} from "@/components/ui/resizable";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/contexts/AuthContext";

const API_BASE_URL = "http://localhost:8000";

interface DataSource {
  id: string;
  type: "wiki" | "slack" | "file" | "web";
  title: string;
  url?: string;
  lastSynced: string;
  status: "ready" | "syncing" | "error";
  group_id?: number | null;
}

interface TeamMember {
  id: number;
  user_id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: string;
  added_at: string;
}

interface Project {
  id: number;
  name: string;
  description: string;
  owner_id: number;
  owner_username: string;
  created_at: string;
  updated_at: string;
  members: TeamMember[];
  sourcesCount: number;
}

const Project = () => {
  const { id } = useParams();
  const { token, user } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [citations, setCitations] = useState<SourceCitation[]>([]);
  const [fullSourceContent, setFullSourceContent] =
    useState<FullSourceContent | null>(null);
  const [isLoadingFullContent, setIsLoadingFullContent] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isProjectLoading, setIsProjectLoading] = useState(true);
  const [isAddSourceOpen, setIsAddSourceOpen] = useState(false);
  const [activeSourceId, setActiveSourceId] = useState<string>();
  const [isEditingTitle, setIsEditingTitle] = useState(false);
  const [editedTitle, setEditedTitle] = useState("");
  const [showTeamPanel, setShowTeamPanel] = useState(false);
  const titleInputRef = useRef<HTMLInputElement>(null);

  // 선택된 소스 ID 목록 (다중 선택)
  const [selectedSourceIds, setSelectedSourceIds] = useState<Set<string>>(
    new Set()
  );

  // API 호출 헬퍼 함수 (토큰 포함)
  const fetchWithAuth = async (url: string, options: RequestInit = {}) => {
    const headers = {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    };

    return fetch(url, {
      ...options,
      headers,
    });
  };

  // 프로젝트 정보 및 소스 불러오기
  useEffect(() => {
    if (id) {
      fetchProject(id);
      fetchSources(id);
      loadCachedMessages(id);
    }
  }, [id]);

  // 제목 편집 모드 진입 시 input에 포커스
  useEffect(() => {
    if (isEditingTitle && titleInputRef.current) {
      titleInputRef.current.focus();
      titleInputRef.current.select();
    }
  }, [isEditingTitle]);

  // 메시지가 변경될 때마다 localStorage에 저장
  useEffect(() => {
    if (id && messages.length > 0) {
      saveCachedMessages(id, messages);
    }
  }, [id, messages]);

  const loadCachedMessages = (projectId: string) => {
    try {
      const key = `chat_messages_${projectId}`;
      const cached = localStorage.getItem(key);

      if (cached) {
        const { messages: cachedMessages, timestamp } = JSON.parse(cached);
        const now = Date.now();
        const oneDay = 24 * 60 * 60 * 1000; // 1일 (밀리초)

        // 1일이 지났는지 확인
        if (now - timestamp < oneDay) {
          // 타임스탬프 복원 (문자열을 Date 객체로)
          const restoredMessages = cachedMessages.map((msg: any) => ({
            ...msg,
            timestamp: new Date(msg.timestamp),
          }));
          setMessages(restoredMessages);
          console.log(
            `✅ Loaded ${restoredMessages.length} cached messages for project ${projectId}`
          );
        } else {
          // 1일 지난 캐시 삭제
          localStorage.removeItem(key);
          console.log(`🗑️ Removed expired cache for project ${projectId}`);
        }
      }
    } catch (error) {
      console.error("Error loading cached messages:", error);
    }
  };

  const saveCachedMessages = (projectId: string, messages: Message[]) => {
    try {
      const key = `chat_messages_${projectId}`;
      const cacheData = {
        messages,
        timestamp: Date.now(),
      };
      localStorage.setItem(key, JSON.stringify(cacheData));
    } catch (error) {
      console.error("Error saving cached messages:", error);
    }
  };

  const fetchProject = async (projectId: string) => {
    setIsProjectLoading(true);
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}`
      );
      if (!response.ok) {
        throw new Error("Failed to fetch project");
      }
      const data = await response.json();
      setProject(data);
    } catch (err) {
      console.error("Error fetching project:", err);
    } finally {
      setIsProjectLoading(false);
    }
  };

  const fetchSources = async (projectId: string) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}/sources`
      );
      if (!response.ok) {
        throw new Error("Failed to fetch sources");
      }
      const data = await response.json();
      setSources(data.sources);
    } catch (err) {
      console.error("Error fetching sources:", err);
    }
  };

  const handleSendMessage = async (content: string) => {
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      // 선택된 소스가 있으면 해당 소스만 검색, 없으면 전체 검색
      const queryBody: any = { question: content };
      if (selectedSourceIds.size > 0) {
        queryBody.source_ids = Array.from(selectedSourceIds);
        console.log("🔍 Querying with selected sources:", queryBody.source_ids);
      } else {
        console.log("🔍 Querying all sources");
      }

      // 프로젝트별 쿼리 엔드포인트 사용
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}/query`,
        {
          method: "POST",
          body: JSON.stringify(queryBody),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to fetch response");
      }

      const data = await response.json();

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: data.answer,
        sources: data.sources.map((s: any) => ({ id: s.id, title: s.title })),
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, assistantMessage]);

      // 답변이 보여지는 시점에 fullSourceContent 초기화하고 citations 우선 표시
      setFullSourceContent(null);
      setActiveSourceId(undefined);
      setCitations(data.sources);
    } catch (error) {
      console.error("Error fetching response:", error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content:
          "Sorry, I encountered an error while processing your request. Please make sure the backend server is running.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClearChat = () => {
    setMessages([]);
    setCitations([]);
    setFullSourceContent(null);
    setActiveSourceId(undefined);

    // localStorage에서도 삭제
    if (id) {
      const key = `chat_messages_${id}`;
      localStorage.removeItem(key);
      console.log(`🗑️ Cleared chat cache for project ${id}`);
    }
  };

  const handleAddSource = async (source: {
    type: "wiki" | "slack" | "file";
    title: string;
    url?: string;
  }) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}/sources`,
        {
          method: "POST",
          body: JSON.stringify({
            type: source.type,
            title: source.title,
            url: source.url,
          }),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to add source");
      }

      const newSource = await response.json();
      setSources((prev) => [...prev, newSource]);

      // 3초 후에 상태를 ready로 업데이트 (시뮬레이션)
      setTimeout(async () => {
        try {
          await fetchWithAuth(
            `${API_BASE_URL}/api/projects/${id}/sources/${newSource.id}/status?status=ready`,
            {
              method: "PUT",
            }
          );
          setSources((prev) =>
            prev.map((s) =>
              s.id === newSource.id ? { ...s, status: "ready" as const } : s
            )
          );
        } catch (err) {
          console.error("Error updating source status:", err);
        }
      }, 3000);
    } catch (err) {
      console.error("Error adding source:", err);
      // Fallback: 로컬에 추가
      const newSource: DataSource = {
        id: Date.now().toString(),
        type: source.type,
        title: source.title,
        url: source.url,
        lastSynced: "Just now",
        status: "syncing",
      };
      setSources((prev) => [...prev, newSource]);

      setTimeout(() => {
        setSources((prev) =>
          prev.map((s) =>
            s.id === newSource.id ? { ...s, status: "ready" as const } : s
          )
        );
      }, 3000);
    }
  };

  const handleDeleteSource = async (sourceId: string) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}/sources/${sourceId}`,
        {
          method: "DELETE",
        }
      );

      if (!response.ok) {
        throw new Error("Failed to delete source");
      }

      setSources((prev) => prev.filter((s) => s.id !== sourceId));
    } catch (err) {
      console.error("Error deleting source:", err);
    }
  };

  const handleSyncSource = async (sourceId: string) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}/sources/${sourceId}/sync`,
        {
          method: "POST",
        }
      );

      if (!response.ok) {
        throw new Error("Failed to sync source");
      }

      // 상태를 syncing으로 업데이트
      setSources((prev) =>
        prev.map((s) =>
          s.id === sourceId ? { ...s, status: "syncing" as const } : s
        )
      );

      // 3초 후에 완료로 설정
      setTimeout(() => {
        setSources((prev) =>
          prev.map((s) =>
            s.id === sourceId
              ? { ...s, status: "ready" as const, lastSynced: "Just now" }
              : s
          )
        );
      }, 3000);
    } catch (err) {
      console.error("Error syncing source:", err);
    }
  };

  const handleUpdateSource = async (
    sourceId: string,
    settings: SourceSettings
  ) => {
    try {
      // 로컬 상태 업데이트 (백엔드 API는 나중에 추가 가능)
      setSources((prev) =>
        prev.map((s) =>
          s.id === sourceId
            ? { ...s, title: settings.title, lastSynced: "Just now" }
            : s
        )
      );

      console.log(`✅ Updated source ${sourceId} settings:`, settings);

      // TODO: 백엔드 API 호출 (선택사항)
      // const response = await fetch(
      //   `${API_BASE_URL}/api/projects/${id}/sources/${sourceId}`,
      //   {
      //     method: "PATCH",
      //     headers: { "Content-Type": "application/json" },
      //     body: JSON.stringify(settings),
      //   }
      // );
    } catch (err) {
      console.error("Error updating source:", err);
    }
  };

  const handleStartEditTitle = () => {
    if (project) {
      setEditedTitle(project.name);
      setIsEditingTitle(true);
    }
  };

  const handleSaveTitle = async () => {
    if (!editedTitle.trim() || !project || !id) {
      setIsEditingTitle(false);
      return;
    }

    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}`,
        {
          method: "PUT",
          body: JSON.stringify({
            name: editedTitle,
            description: project.description,
          }),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to update project");
      }

      const updatedProject = await response.json();
      setProject(updatedProject);
      setIsEditingTitle(false);
    } catch (err) {
      console.error("Error updating project title:", err);
      setIsEditingTitle(false);
    }
  };

  const handleCancelEdit = () => {
    setIsEditingTitle(false);
    setEditedTitle("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleSaveTitle();
    } else if (e.key === "Escape") {
      handleCancelEdit();
    }
  };

  const handleSourceClick = async (sourceId: string) => {
    // 이미 로드된 소스를 다시 클릭하면 해제하고 citations로 돌아감
    if (fullSourceContent?.id === sourceId && !isLoadingFullContent) {
      setFullSourceContent(null);
      setActiveSourceId(undefined);
      return;
    }

    setIsLoadingFullContent(true);
    setFullSourceContent(null);
    setActiveSourceId(sourceId);

    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${id}/sources/${sourceId}/content`
      );

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.error(
          "Failed to fetch source content:",
          response.status,
          errorData
        );
        throw new Error(errorData.detail || "Failed to fetch source content");
      }

      const data = await response.json();
      console.log("✅ Source content loaded:", data);
      setFullSourceContent(data);
    } catch (error) {
      console.error("Error fetching source content:", error);
      // 에러 시 기본 citations 목록으로 돌아감
      setFullSourceContent(null);
      setActiveSourceId(undefined);
    } finally {
      setIsLoadingFullContent(false);
    }
  };

  if (isProjectLoading) {
    return (
      <div className="h-screen flex flex-col bg-background">
        <Navbar />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <Loader2 className="h-10 w-10 animate-spin text-primary mx-auto mb-4" />
            <p className="text-muted-foreground">Loading project...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-background">
      <Navbar />

      {/* Project header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between px-6 py-3 border-b border-border/50 mt-16"
      >
        <div className="flex items-center gap-4">
          <Link to="/">
            <Button variant="ghost" size="icon" className="h-8 w-8">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
          <div className="flex-1">
            {isEditingTitle ? (
              <div className="flex items-center gap-2">
                <Input
                  ref={titleInputRef}
                  value={editedTitle}
                  onChange={(e) => setEditedTitle(e.target.value)}
                  onKeyDown={handleKeyDown}
                  className="h-8 font-semibold"
                  placeholder="Project name"
                />
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 text-green-600 hover:text-green-700 hover:bg-green-50"
                  onClick={handleSaveTitle}
                >
                  <Check className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 text-red-600 hover:text-red-700 hover:bg-red-50"
                  onClick={handleCancelEdit}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            ) : (
              <div className="flex items-center gap-2 group">
                <h1 className="font-semibold text-foreground">
                  {project?.name || "Project"}
                </h1>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6 opacity-0 group-hover:opacity-100 transition-opacity"
                  onClick={handleStartEditTitle}
                >
                  <Pencil className="h-3 w-3" />
                </Button>
              </div>
            )}
            <p className="text-sm text-muted-foreground">
              {project?.description || ""}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Button
              variant={showTeamPanel ? "secondary" : "ghost"}
              size="sm"
              onClick={() => setShowTeamPanel(!showTeamPanel)}
            >
              <Users className="h-4 w-4 mr-1.5" />
              Team ({project?.members.length || 0})
            </Button>

            {/* Team Management Panel (Dropdown style) */}
            <AnimatePresence>
              {showTeamPanel && project && user && (
                <TeamManagementPanel
                  projectId={project.id}
                  members={project.members}
                  ownerId={project.owner_id}
                  currentUserId={
                    project.members.find((m) => m.username === user.username)
                      ?.user_id || project.owner_id
                  }
                  currentUserName={user.full_name || user.username}
                  onMembersChange={() => id && fetchProject(id)}
                  onClose={() => setShowTeamPanel(false)}
                />
              )}
            </AnimatePresence>
          </div>
          <Button variant="outline" size="sm">
            <Settings className="h-4 w-4 mr-1.5" />
            Settings
          </Button>
        </div>
      </motion.div>

      {/* Three-column layout with resizable panels */}
      <ResizablePanelGroup direction="horizontal" className="flex-1">
        {/* Left sidebar - Data Sources */}
        <ResizablePanel defaultSize={20} minSize={15} maxSize={35}>
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="h-full"
          >
            <HierarchicalDataSourcesSidebar
              projectId={id || ""}
              onAddSource={() => setIsAddSourceOpen(true)}
              onDeleteSource={handleDeleteSource}
              onSyncSource={handleSyncSource}
              onUpdateSource={handleUpdateSource}
              onSourceClick={handleSourceClick}
              projectMembers={project?.members || []}
              activeSourceId={activeSourceId}
              selectedSourceIds={selectedSourceIds}
              onSelectedSourceIdsChange={setSelectedSourceIds}
            />
          </motion.div>
        </ResizablePanel>

        <ResizableHandle withHandle />

        {/* Center - Chat Interface */}
        <ResizablePanel defaultSize={50} minSize={30}>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="h-full"
          >
            <ChatInterface
              messages={messages}
              onSendMessage={handleSendMessage}
              onClearChat={handleClearChat}
              isLoading={isLoading}
              onSourceClick={handleSourceClick}
            />
          </motion.div>
        </ResizablePanel>

        <ResizableHandle withHandle />

        {/* Right sidebar - Sources Panel */}
        <ResizablePanel defaultSize={30} minSize={20} maxSize={40}>
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.2 }}
            className="h-full"
          >
            <SourcesPanel
              sources={citations}
              activeSourceId={activeSourceId}
              onSourceClick={handleSourceClick}
              currentAnswer={
                messages.length > 0
                  ? messages[messages.length - 1]?.content
                  : undefined
              }
              fullSourceContent={fullSourceContent}
              isLoadingFullContent={isLoadingFullContent}
            />
          </motion.div>
        </ResizablePanel>
      </ResizablePanelGroup>

      <AddSourceModal
        isOpen={isAddSourceOpen}
        onClose={() => setIsAddSourceOpen(false)}
        projectId={id}
        onAdd={handleAddSource}
        onWikiAdded={(source) => {
          // Wiki 소스가 추가되면 소스 목록 새로고침
          if (id) {
            fetchSources(id);
          }
        }}
      />
    </div>
  );
};

export default Project;
