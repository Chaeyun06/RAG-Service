import {
  Plus,
  FileText,
  MessageSquare,
  Globe,
  MoreHorizontal,
  RefreshCw,
  Trash2,
  Settings,
  Folder,
  ChevronRight,
  ChevronDown,
  ArrowLeft,
  Edit2,
  FolderOpen,
  X,
  CheckSquare,
  Square,
  Search,
} from "lucide-react";
import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { SourceSettingsModal, SourceSettings } from "./SourceSettingsModal";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export interface DataSource {
  id: string;
  type: "wiki" | "slack" | "file" | "web";
  title: string;
  url?: string;
  lastSynced: string;
  status: "ready" | "syncing" | "error";
  group_id?: number | null;
}

export interface DataSourceGroup {
  id: number;
  name: string;
  parent_id: number | null;
  keyword?: string;
  created_at: string;
  updated_at: string;
  children_count: number;
  sources_count: number;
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

interface HierarchicalDataSourcesSidebarProps {
  projectId: string;
  onAddSource: () => void;
  onDeleteSource?: (sourceId: string) => void;
  onSyncSource?: (sourceId: string) => void;
  onUpdateSource?: (sourceId: string, settings: SourceSettings) => void;
  onSourceClick?: (sourceId: string) => void;
  projectMembers?: TeamMember[];
  activeSourceId?: string;
  selectedSourceIds?: Set<string>;
  onSelectedSourceIdsChange?: (selectedIds: Set<string>) => void;
}

const sourceIcons = {
  wiki: Globe,
  slack: MessageSquare,
  file: FileText,
  web: Globe,
};

const statusLabels = {
  ready: "Ready",
  syncing: "Syncing...",
  error: "Error",
};

export function HierarchicalDataSourcesSidebar({
  projectId,
  onAddSource,
  onDeleteSource,
  onSyncSource,
  onUpdateSource,
  onSourceClick,
  projectMembers = [],
  activeSourceId,
  selectedSourceIds = new Set(),
  onSelectedSourceIdsChange,
}: HierarchicalDataSourcesSidebarProps) {
  console.log(
    "🎯 HierarchicalDataSourcesSidebar mounted with projectId:",
    projectId
  );

  const [groups, setGroups] = useState<DataSourceGroup[]>([]);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [currentParentId, setCurrentParentId] = useState<number | null>(null);
  const [navigationStack, setNavigationStack] = useState<
    Array<{ id: number | null; name: string }>
  >([{ id: null, name: "Root" }]);
  const [settingsSource, setSettingsSource] = useState<DataSource | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [editingGroupId, setEditingGroupId] = useState<number | null>(null);
  const [editingGroupName, setEditingGroupName] = useState("");
  const [loading, setLoading] = useState(false);
  const [authError, setAuthError] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    console.log(
      "🔄 useEffect triggered - projectId:",
      projectId,
      "currentParentId:",
      currentParentId
    );
    // 검색어가 있으면 전체 검색, 없으면 계층 구조 조회
    if (searchQuery.trim()) {
      fetchSearchResults();
    } else {
      fetchHierarchicalData();
    }
  }, [projectId, currentParentId, searchQuery]);

  const fetchHierarchicalData = async () => {
    if (!projectId) return;

    setLoading(true);
    try {
      const token = localStorage.getItem("token");

      // 디버깅: 토큰 존재 여부 확인
      console.log("🔍 Checking token in localStorage...");
      console.log("🔍 localStorage keys:", Object.keys(localStorage));
      console.log(
        "🔍 access_token value:",
        token ? `found (${token.substring(0, 20)}...)` : "NOT FOUND"
      );

      if (!token) {
        console.error("❌ No access token found in localStorage");
        // 토큰이 없어도 일단 시도해보기
        console.log("⚠️ Attempting to fetch without token...");
      } else {
        console.log("🔑 Token found, length:", token.length);
      }

      const params = new URLSearchParams();
      if (currentParentId !== null) {
        params.append("parent_id", currentParentId.toString());
      }

      const url = `http://localhost:8000/api/projects/${projectId}/sources/hierarchy?${params}`;
      console.log("📡 Fetching:", url);

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      console.log("📥 Response status:", response.status);

      if (response.status === 401) {
        console.error("❌ Authentication failed (401). Token may be expired.");
        console.log("🔄 Try logging out and logging back in.");
        setAuthError(true);
        return;
      }

      if (response.ok) {
        const data = await response.json();
        console.log("✅ Data received:", data);
        setGroups(data.groups || []);
        setSources(data.sources || []);
      } else {
        const errorText = await response.text();
        console.error(
          "❌ Failed to fetch hierarchical data:",
          response.status,
          errorText
        );
      }
    } catch (error) {
      console.error("❌ Exception in fetchHierarchicalData:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSearchResults = async () => {
    if (!projectId || !searchQuery.trim()) return;

    setLoading(true);
    try {
      const token = localStorage.getItem("token");

      const url = `http://localhost:8000/api/projects/${projectId}/sources/search?query=${encodeURIComponent(
        searchQuery
      )}`;
      console.log("🔍 Searching:", url);

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      console.log("📥 Search response status:", response.status);

      if (response.status === 401) {
        console.error("❌ Authentication failed (401). Token may be expired.");
        setAuthError(true);
        return;
      }

      if (response.ok) {
        const data = await response.json();
        console.log("✅ Search results received:", data);
        setGroups(data.groups || []);
        setSources(data.sources || []);
      } else {
        const errorText = await response.text();
        console.error("❌ Failed to search:", response.status, errorText);
      }
    } catch (error) {
      console.error("❌ Exception in fetchSearchResults:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleNavigateToGroup = (group: DataSourceGroup) => {
    // 검색 모드일 때는 네비게이션 비활성화
    if (isSearchMode) {
      // 검색을 지우고 해당 그룹으로 이동
      setSearchQuery("");
      setCurrentParentId(group.id);
      setNavigationStack([
        ...navigationStack,
        { id: group.id, name: group.name },
      ]);
      return;
    }

    setCurrentParentId(group.id);
    setNavigationStack([
      ...navigationStack,
      { id: group.id, name: group.name },
    ]);
  };

  const handleNavigateBack = () => {
    if (navigationStack.length > 1) {
      const newStack = navigationStack.slice(0, -1);
      setNavigationStack(newStack);
      setCurrentParentId(newStack[newStack.length - 1].id);
    }
  };

  const handleDeleteGroup = async (groupId: number) => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `http://localhost:8000/api/projects/${projectId}/groups/${groupId}`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        fetchHierarchicalData();
      }
    } catch (error) {
      console.error("Failed to delete group:", error);
    }
  };

  const handleStartEditGroup = (group: DataSourceGroup) => {
    setEditingGroupId(group.id);
    setEditingGroupName(group.name);
  };

  const handleSaveGroupName = async (groupId: number) => {
    if (!editingGroupName.trim()) return;

    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `http://localhost:8000/api/projects/${projectId}/groups/${groupId}`,
        {
          method: "PUT",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ name: editingGroupName }),
        }
      );

      if (response.ok) {
        setEditingGroupId(null);
        setEditingGroupName("");
        fetchHierarchicalData();
      }
    } catch (error) {
      console.error("Failed to update group name:", error);
    }
  };

  const handleCancelEdit = () => {
    setEditingGroupId(null);
    setEditingGroupName("");
  };

  const handleOpenSettings = (source: DataSource) => {
    setSettingsSource(source);
    setIsSettingsOpen(true);
  };

  const handleSaveSettings = (sourceId: string, settings: SourceSettings) => {
    onUpdateSource?.(sourceId, settings);
  };

  const handleMoveSource = async (
    sourceId: string,
    targetGroupId: number | null
  ) => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `http://localhost:8000/api/projects/${projectId}/sources/${sourceId}/move`,
        {
          method: "PUT",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ target_group_id: targetGroupId }),
        }
      );

      if (response.ok) {
        fetchHierarchicalData();
      }
    } catch (error) {
      console.error("Failed to move source:", error);
    }
  };

  // 폴더 및 하위 소스를 가져오는 함수
  const fetchGroupWithAllSources = async (
    groupId: number
  ): Promise<string[]> => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `http://localhost:8000/api/projects/${projectId}/groups/${groupId}/sources`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        const data = await response.json();
        return data.source_ids || [];
      }
    } catch (error) {
      console.error("Failed to fetch group sources:", error);
    }
    return [];
  };

  // 소스 선택/해제 토글
  const handleToggleSource = (sourceId: string) => {
    if (!onSelectedSourceIdsChange) return;

    const newSelected = new Set(selectedSourceIds);
    if (newSelected.has(sourceId)) {
      newSelected.delete(sourceId);
    } else {
      newSelected.add(sourceId);
    }
    onSelectedSourceIdsChange(newSelected);
  };

  // 폴더 선택/해제 토글 (하위 소스 모두 포함)
  const handleToggleGroup = async (group: DataSourceGroup) => {
    if (!onSelectedSourceIdsChange) return;

    // 현재 폴더의 모든 하위 소스 가져오기
    const groupSourceIds = await fetchGroupWithAllSources(group.id);
    const newSelected = new Set(selectedSourceIds);

    // 하나라도 선택되지 않았으면 모두 선택, 모두 선택되어 있으면 모두 해제
    const allSelected = groupSourceIds.every((id) => newSelected.has(id));

    if (allSelected) {
      // 모두 해제
      groupSourceIds.forEach((id) => newSelected.delete(id));
    } else {
      // 모두 선택
      groupSourceIds.forEach((id) => newSelected.add(id));
    }

    onSelectedSourceIdsChange(newSelected);
  };

  // 소스가 선택되었는지 확인
  const isSourceSelected = (sourceId: string) => {
    return selectedSourceIds.has(sourceId);
  };

  // 검색 모드가 활성화되었는지 확인
  const isSearchMode = searchQuery.trim() !== "";

  // 검색 모드일 때는 서버에서 필터링된 결과를 받으므로 클라이언트 필터링 불필요
  // 일반 모드일 때는 현재 뎁스의 결과만 표시
  const displayGroups = groups;
  const displaySources = sources;

  const canNavigateBack = navigationStack.length > 1;

  console.log("🎨 Rendering HierarchicalDataSourcesSidebar:", {
    groups: groups.length,
    sources: sources.length,
    loading,
    authError,
    currentParentId,
  });

  return (
    <div className="flex h-full flex-col border-r border-border/50 bg-sidebar">
      {/* Header */}
      <div className="flex items-center justify-between px-4 border-b border-border/50 h-[57px]">
        <div className="flex items-center gap-2 flex-1 min-w-0">
          {canNavigateBack && (
            <Button
              variant="ghost"
              size="icon"
              onClick={handleNavigateBack}
              className="h-7 w-7 shrink-0"
            >
              <ArrowLeft className="h-4 w-4" />
            </Button>
          )}
          <h2 className="font-semibold text-foreground text-sm truncate">
            {navigationStack[navigationStack.length - 1].name}
          </h2>
        </div>
        <Button
          variant="glow"
          size="sm"
          onClick={onAddSource}
          className="gap-1 h-7 px-2 text-xs shrink-0"
        >
          <Plus className="h-3.5 w-3.5" />
          Add
        </Button>
      </div>

      {/* Search Bar */}
      <div className="px-3 py-3 border-b border-border/50 bg-sidebar">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            type="text"
            placeholder="Search all sources..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9 h-9 text-sm bg-background/50 border-border/50 focus:bg-background"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery("")}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
        {isSearchMode && (
          <p className="text-xs text-muted-foreground mt-2">
            Searching across all folders...
          </p>
        )}
      </div>

      <ScrollArea className="flex-1">
        <div className="p-3 space-y-2">
          {authError ? (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <div className="h-12 w-12 rounded-full bg-destructive/10 flex items-center justify-center mb-3">
                <X className="h-6 w-6 text-destructive" />
              </div>
              <p className="text-sm font-medium text-foreground mb-2">
                Authentication Error
              </p>
              <p className="text-xs text-muted-foreground mb-4">
                Your session may have expired. Please log out and log back in.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  localStorage.removeItem("access_token");
                  window.location.href = "/login";
                }}
              >
                Go to Login
              </Button>
            </div>
          ) : loading ? (
            <div className="flex items-center justify-center py-8">
              <div className="text-sm text-muted-foreground">Loading...</div>
            </div>
          ) : groups.length === 0 && sources.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <div className="h-12 w-12 rounded-full bg-muted flex items-center justify-center mb-3">
                <FileText className="h-6 w-6 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                No data sources yet. Add your first source to start building
                your knowledge base.
              </p>
              <Button variant="outline" size="sm" onClick={onAddSource}>
                <Plus className="h-4 w-4 mr-1.5" />
                Add Data Source
              </Button>
            </div>
          ) : displayGroups.length === 0 && displaySources.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <div className="h-12 w-12 rounded-full bg-muted flex items-center justify-center mb-3">
                <Search className="h-6 w-6 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground mb-2">
                No results found
              </p>
              <p className="text-xs text-muted-foreground">
                Try a different search term
              </p>
            </div>
          ) : (
            <>
              {/* Groups/Folders */}
              {displayGroups.map((group, index) => (
                <div
                  key={`group-${group.id}`}
                  className="group glass-panel p-3 hover:bg-sidebar-accent/50 transition-colors animate-in fade-in-50 slide-in-from-left-5"
                  style={{ animationDelay: `${index * 30}ms` }}
                >
                  {editingGroupId === group.id ? (
                    <div className="flex items-center gap-2">
                      <Input
                        value={editingGroupName}
                        onChange={(e) => setEditingGroupName(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            handleSaveGroupName(group.id);
                          } else if (e.key === "Escape") {
                            handleCancelEdit();
                          }
                        }}
                        className="h-8 text-sm"
                        autoFocus
                      />
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleSaveGroupName(group.id)}
                        className="h-8 px-2"
                      >
                        Save
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={handleCancelEdit}
                        className="h-8 px-2"
                      >
                        Cancel
                      </Button>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      {/* 체크박스 */}
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleToggleGroup(group);
                        }}
                        className="shrink-0 p-1 hover:bg-sidebar-accent rounded transition-colors"
                      >
                        <Square className="h-4 w-4 text-muted-foreground" />
                      </button>

                      <button
                        onClick={() => handleNavigateToGroup(group)}
                        className="flex items-center gap-3 min-w-0 flex-1 text-left"
                      >
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-amber-500/10 border border-amber-500/20">
                          <FolderOpen className="h-4 w-4 text-amber-500" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-medium text-foreground break-words">
                            {group.name}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {group.sources_count} items
                            {group.children_count > 0 &&
                              ` · ${group.children_count} folders`}
                          </p>
                        </div>
                        <ChevronRight className="h-4 w-4 text-muted-foreground shrink-0" />
                      </button>

                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                          >
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem
                            onClick={() => handleStartEditGroup(group)}
                          >
                            <Edit2 className="mr-2 h-4 w-4" />
                            Rename
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive focus:text-destructive"
                            onClick={() => handleDeleteGroup(group.id)}
                          >
                            <Trash2 className="mr-2 h-4 w-4" />
                            Delete
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  )}
                </div>
              ))}

              {/* Sources */}
              {displaySources.map((source, index) => {
                const Icon = sourceIcons[source.type];
                const isActive = activeSourceId === source.id;
                const isSelected = isSourceSelected(source.id);

                return (
                  <div
                    key={`source-${source.id}`}
                    className={cn(
                      "group glass-panel p-3 hover:bg-sidebar-accent/50 transition-colors cursor-pointer animate-in fade-in-50 slide-in-from-left-5",
                      isActive && "ring-2 ring-primary shadow-lg",
                      isSelected && "bg-primary/10 border-primary/30"
                    )}
                    style={{
                      animationDelay: `${
                        (displayGroups.length + index) * 30
                      }ms`,
                    }}
                    draggable
                    onDragStart={(e: React.DragEvent<HTMLDivElement>) => {
                      e.dataTransfer.setData("sourceId", source.id);
                      e.dataTransfer.effectAllowed = "move";
                    }}
                    onClick={(e) => {
                      // 드롭다운 메뉴나 체크박스 클릭은 무시
                      if (
                        (e.target as HTMLElement).closest(
                          ".dropdown-trigger"
                        ) ||
                        (e.target as HTMLElement).closest(".checkbox-trigger")
                      ) {
                        return;
                      }
                      console.log(
                        "🔍 Source clicked:",
                        source.id,
                        source.title
                      );
                      onSourceClick?.(source.id);
                    }}
                  >
                    <div className="flex items-start gap-2">
                      {/* 체크박스 */}
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleToggleSource(source.id);
                        }}
                        className="checkbox-trigger shrink-0 p-1 hover:bg-sidebar-accent rounded transition-colors mt-0.5"
                      >
                        {isSelected ? (
                          <CheckSquare className="h-4 w-4 text-primary" />
                        ) : (
                          <Square className="h-4 w-4 text-muted-foreground" />
                        )}
                      </button>

                      <div className="flex items-start gap-3 min-w-0 flex-1">
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary/10 border border-primary/20">
                          <Icon className="h-4 w-4 text-primary" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2 flex-wrap">
                            <p className="text-sm font-medium text-foreground break-words">
                              {source.title}
                            </p>
                            {source.type === "wiki" && (
                              <Badge
                                variant="secondary"
                                className="text-[10px] px-1.5 py-0 h-4"
                              >
                                WIKI
                              </Badge>
                            )}
                          </div>
                          <div className="flex items-center gap-2 mt-1">
                            <span
                              className={`status-dot ${
                                source.status === "ready"
                                  ? "status-dot-success"
                                  : source.status === "syncing"
                                  ? "status-dot-warning"
                                  : "status-dot-error"
                              }`}
                            />
                            <span className="text-xs text-muted-foreground">
                              {statusLabels[source.status]}
                            </span>
                          </div>
                          <p className="text-xs text-muted-foreground mt-1 break-words">
                            Last synced: {source.lastSynced}
                          </p>
                        </div>
                      </div>

                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity dropdown-trigger"
                            onClick={(e) => e.stopPropagation()}
                          >
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem
                            onClick={(e) => {
                              e.stopPropagation();
                              onSyncSource?.(source.id);
                            }}
                          >
                            <RefreshCw className="mr-2 h-4 w-4" />
                            Refresh
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            onClick={(e) => {
                              e.stopPropagation();
                              handleOpenSettings(source);
                            }}
                          >
                            <Settings className="mr-2 h-4 w-4" />
                            Settings
                          </DropdownMenuItem>
                          {currentParentId !== null && (
                            <DropdownMenuItem
                              onClick={(e) => {
                                e.stopPropagation();
                                handleMoveSource(source.id, null);
                              }}
                            >
                              <ArrowLeft className="mr-2 h-4 w-4" />
                              Move to Root
                            </DropdownMenuItem>
                          )}
                          <DropdownMenuItem
                            className="text-destructive focus:text-destructive"
                            onClick={(e) => {
                              e.stopPropagation();
                              onDeleteSource?.(source.id);
                            }}
                          >
                            <Trash2 className="mr-2 h-4 w-4" />
                            Remove
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </div>
                  </div>
                );
              })}
            </>
          )}
        </div>
      </ScrollArea>

      {/* Settings Modal */}
      <SourceSettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        source={settingsSource}
        onSave={handleSaveSettings}
        projectId={projectId}
        projectMembers={projectMembers}
      />
    </div>
  );
}
