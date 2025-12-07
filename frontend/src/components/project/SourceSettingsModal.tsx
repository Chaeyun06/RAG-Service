import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Save, UserX, UserCheck, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAuth } from "@/contexts/AuthContext";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";

const API_BASE_URL = "http://localhost:8000";

interface TeamMember {
  id: number;
  user_id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: string;
  added_at: string;
}

interface BlockedUser {
  id: number;
  user_id: number;
  username: string;
  email: string;
  full_name: string | null;
  blocked_at: string;
}

interface SourceSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  source: {
    id: string;
    type: string;
    title: string;
    url?: string;
  } | null;
  onSave: (sourceId: string, settings: SourceSettings) => void;
  projectId: string;
  projectMembers: TeamMember[];
}

export interface SourceSettings {
  title: string;
  autoSync: boolean;
  syncFrequency: string;
}

export function SourceSettingsModal({
  isOpen,
  onClose,
  source,
  onSave,
  projectId,
  projectMembers,
}: SourceSettingsModalProps) {
  const { token } = useAuth();
  const [title, setTitle] = useState(source?.title || "");
  const [autoSync, setAutoSync] = useState(true);
  const [syncFrequency, setSyncFrequency] = useState("daily");
  const [blockedUsers, setBlockedUsers] = useState<BlockedUser[]>([]);
  const [isLoadingRestrictions, setIsLoadingRestrictions] = useState(false);
  const [isBlockingUser, setIsBlockingUser] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState<string>("");

  // API 호출 헬퍼 함수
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

  // 차단된 사용자 목록 로드
  const loadBlockedUsers = async () => {
    if (!source || !projectId) {
      console.log("❌ loadBlockedUsers: source or projectId missing", { source, projectId });
      return;
    }
    
    console.log("🔍 Loading blocked users for source:", source.id, "in project:", projectId);
    setIsLoadingRestrictions(true);
    try {
      const url = `${API_BASE_URL}/api/projects/${projectId}/sources/${source.id}/restrictions`;
      console.log("📡 API URL:", url);
      
      const response = await fetchWithAuth(url);
      
      console.log("📥 Response status:", response.status);
      
      if (response.ok) {
        const data = await response.json();
        console.log("✅ Blocked users data:", data);
        setBlockedUsers(data.blocked_users || []);
      } else {
        const errorData = await response.json();
        console.error("❌ Failed to load blocked users:", errorData);
      }
    } catch (error) {
      console.error("❌ Exception loading blocked users:", error);
    } finally {
      setIsLoadingRestrictions(false);
    }
  };

  // source가 변경될 때마다 초기화
  useEffect(() => {
    console.log("🔄 Source changed:", source);
    console.log("🔄 Project ID:", projectId);
    console.log("🔄 Project Members:", projectMembers);
    
    if (source) {
      setTitle(source.title);
      loadBlockedUsers();
    }
  }, [source, projectId]);

  const handleSave = () => {
    if (source) {
      onSave(source.id, {
        title,
        autoSync,
        syncFrequency,
      });
      onClose();
    }
  };

  const handleBlockUser = async (userId: number) => {
    if (!source || !projectId) return;
    
    setIsBlockingUser(true);
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}/sources/${source.id}/restrictions`,
        {
          method: "POST",
          body: JSON.stringify({ user_id: userId }),
        }
      );
      
      if (response.ok) {
        await loadBlockedUsers();
        setSelectedUserId(""); // 선택 초기화
      } else {
        const error = await response.json();
        alert(error.detail || "Failed to block user");
      }
    } catch (error) {
      console.error("Failed to block user:", error);
      alert("Failed to block user");
    } finally {
      setIsBlockingUser(false);
    }
  };

  const handleBlockSelectedUser = () => {
    if (!selectedUserId) return;
    handleBlockUser(parseInt(selectedUserId));
  };

  const handleUnblockUser = async (restrictionId: number) => {
    if (!source || !projectId) return;
    
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}/sources/${source.id}/restrictions/${restrictionId}`,
        {
          method: "DELETE",
        }
      );
      
      if (response.ok) {
        await loadBlockedUsers();
      } else {
        const error = await response.json();
        alert(error.detail || "Failed to unblock user");
      }
    } catch (error) {
      console.error("Failed to unblock user:", error);
      alert("Failed to unblock user");
    }
  };

  // Owner를 제외한 차단 가능한 멤버 목록
  const blockableMembers = projectMembers.filter(
    (member) => 
      member.role !== "owner" && 
      !blockedUsers.some((blocked) => blocked.user_id === member.user_id)
  );

  console.log("👥 Total project members:", projectMembers.length);
  console.log("🚫 Blocked users:", blockedUsers.length);
  console.log("✅ Blockable members:", blockableMembers.length);

  if (!source) return null;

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
            <div className="glass-card p-6 w-full max-w-2xl border-2 border-primary/20 shadow-2xl max-h-[90vh] overflow-hidden flex flex-col">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold">Source Settings</h2>
                <Button variant="ghost" size="icon" onClick={onClose}>
                  <X className="h-5 w-5" />
                </Button>
              </div>

              <ScrollArea className="flex-1 pr-4">
                <div className="space-y-6">
                  {/* Title */}
                  <div className="space-y-2">
                    <Label htmlFor="source-title">Title</Label>
                    <Input
                      id="source-title"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="Source title"
                      className="bg-input/50"
                    />
                    <p className="text-xs text-muted-foreground">
                      Display name for this data source
                    </p>
                  </div>

                  {/* Source Type (Read-only) */}
                  <div className="space-y-2">
                    <Label>Type</Label>
                    <div className="flex items-center gap-2 px-3 py-2 rounded-md bg-muted/50">
                      <span className="text-sm font-medium capitalize">
                        {source.type}
                      </span>
                    </div>
                  </div>

                  {/* URL (Read-only) */}
                  {source.url && (
                    <div className="space-y-2">
                      <Label>URL</Label>
                      <div className="px-3 py-2 rounded-md bg-muted/50 text-sm text-muted-foreground break-all">
                        {source.url}
                      </div>
                    </div>
                  )}

                  {/* Auto Sync */}
                  <div className="flex items-center justify-between">
                    <div>
                      <Label>Auto-sync</Label>
                      <p className="text-xs text-muted-foreground">
                        Automatically update this source
                      </p>
                    </div>
                    <Switch checked={autoSync} onCheckedChange={setAutoSync} />
                  </div>

                  {/* Sync Frequency */}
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

                  {/* Access Restrictions */}
                  <div className="space-y-4 pt-4 border-t border-border/50">
                    <div>
                      <Label className="text-base flex items-center gap-2">
                        <UserX className="h-4 w-4" />
                        Access Restrictions
                      </Label>
                      <p className="text-xs text-muted-foreground mt-1">
                        Block specific members from accessing this source
                      </p>
                    </div>

                    {/* Blocked Users List */}
                    {isLoadingRestrictions ? (
                      <div className="flex items-center justify-center py-4">
                        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
                      </div>
                    ) : (
                      <>
                        {blockedUsers.length > 0 && (
                          <div className="space-y-2">
                            <Label className="text-sm">Blocked Members</Label>
                            <div className="space-y-2 p-3 rounded-md bg-muted/30">
                              {blockedUsers.map((blockedUser) => (
                                <div
                                  key={blockedUser.id}
                                  className="flex items-center justify-between p-2 rounded bg-background/50"
                                >
                                  <div className="flex-1">
                                    <div className="text-sm font-medium">
                                      {blockedUser.full_name || blockedUser.username}
                                    </div>
                                    <div className="text-xs text-muted-foreground">
                                      {blockedUser.email}
                                    </div>
                                  </div>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => handleUnblockUser(blockedUser.id)}
                                    className="hover:bg-green-500/20 hover:text-green-500"
                                  >
                                    <UserCheck className="h-4 w-4 mr-1" />
                                    Unblock
                                  </Button>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Add Block */}
                        {blockableMembers.length > 0 && (
                          <div className="space-y-3">
                            <Label className="text-sm font-medium">Block Member</Label>
                            <p className="text-xs text-muted-foreground -mt-2">
                              Select a member to block from accessing this data source
                            </p>
                            <div className="flex gap-2">
                              <Select
                                value={selectedUserId}
                                onValueChange={setSelectedUserId}
                              >
                                <SelectTrigger className="flex-1 bg-input/50">
                                  <SelectValue placeholder="Choose a member to block..." />
                                </SelectTrigger>
                                <SelectContent>
                                  {blockableMembers.map((member) => (
                                    <SelectItem
                                      key={member.id}
                                      value={member.user_id.toString()}
                                    >
                                      <div className="flex items-center gap-2">
                                        <span>{member.full_name || member.username}</span>
                                        <Badge variant="outline" className="text-xs">
                                          {member.role}
                                        </Badge>
                                      </div>
                                    </SelectItem>
                                  ))}
                                </SelectContent>
                              </Select>
                              <Button
                                variant="destructive"
                                onClick={handleBlockSelectedUser}
                                disabled={!selectedUserId || isBlockingUser}
                              >
                                {isBlockingUser ? (
                                  <Loader2 className="h-4 w-4 animate-spin" />
                                ) : (
                                  <>
                                    <UserX className="h-4 w-4 mr-1.5" />
                                    Block
                                  </>
                                )}
                              </Button>
                            </div>
                          </div>
                        )}

                        {blockableMembers.length === 0 && blockedUsers.length === 0 && (
                          <div className="text-sm text-muted-foreground text-center py-4 bg-muted/20 rounded-md">
                            <p className="font-medium mb-1">No members to manage</p>
                            <p className="text-xs">
                              Add team members to this project to manage source access restrictions.
                            </p>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </div>
              </ScrollArea>

              <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-border/50">
                <Button variant="ghost" onClick={onClose}>
                  Cancel
                </Button>
                <Button variant="glow" onClick={handleSave}>
                  <Save className="h-4 w-4 mr-1.5" />
                  Save Changes
                </Button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

