import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  X,
  UserPlus,
  Search,
  Crown,
  Shield,
  Users as UsersIcon,
  Eye,
  MoreVertical,
  Trash2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

interface TeamMember {
  id: number;
  user_id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: string;
  added_at: string;
}

interface User {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
}

interface TeamManagementPanelProps {
  projectId: number;
  members: TeamMember[];
  ownerId: number;
  currentUserId: number;
  currentUserName: string;
  onMembersChange: () => void;
  onClose: () => void;
}

const API_BASE_URL = "http://localhost:8000";

export function TeamManagementPanel({
  projectId,
  members,
  ownerId,
  currentUserId,
  currentUserName,
  onMembersChange,
  onClose,
}: TeamManagementPanelProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<User[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [memberToRemove, setMemberToRemove] = useState<TeamMember | null>(null);
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const modalRef = useRef<HTMLDivElement>(null);

  const isOwner = currentUserId === ownerId;
  const currentMember = members.find((m) => m.user_id === currentUserId);
  const canManageMembers = isOwner || currentMember?.role === "admin";

  // 모달 외부 클릭 감지
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as HTMLElement;

      // AlertDialog가 열려있으면 외부 클릭 무시
      if (memberToRemove) {
        return;
      }

      // DropdownMenu가 열려있으면 외부 클릭 무시
      if (isDropdownOpen) {
        return;
      }

      // AlertDialog 내부 클릭인지 확인
      if (target.closest('[role="alertdialog"]')) {
        return;
      }

      // DropdownMenu 내부 클릭인지 확인
      if (target.closest('[role="menu"]')) {
        return;
      }

      // 모달 외부 클릭인지 확인
      if (modalRef.current && !modalRef.current.contains(target)) {
        onClose();
      }
    };

    // 약간의 지연을 두고 이벤트 리스너 등록
    const timer = setTimeout(() => {
      document.addEventListener("mousedown", handleClickOutside);
    }, 100);

    return () => {
      clearTimeout(timer);
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [onClose, memberToRemove, isDropdownOpen]);

  // 사용자 검색
  useEffect(() => {
    const searchUsers = async () => {
      if (searchQuery.length < 2) {
        setSearchResults([]);
        return;
      }

      setIsSearching(true);
      try {
        const token = localStorage.getItem("token");
        const response = await fetch(
          `${API_BASE_URL}/api/users/search?query=${encodeURIComponent(
            searchQuery
          )}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        if (response.ok) {
          const data = await response.json();
          // 이미 멤버인 사용자는 제외
          const filtered = data.users.filter(
            (user: User) =>
              !members.some((m) => m.user_id === user.id) && user.id !== ownerId
          );
          setSearchResults(filtered);
        }
      } catch (error) {
        console.error("Failed to search users:", error);
      } finally {
        setIsSearching(false);
      }
    };

    const debounce = setTimeout(searchUsers, 300);
    return () => clearTimeout(debounce);
  }, [searchQuery, members, ownerId]);

  const addMember = async (user: User, role: string = "member") => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `${API_BASE_URL}/api/projects/${projectId}/members`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ user_id: user.id, role }),
        }
      );

      if (response.ok) {
        setSearchQuery("");
        setSearchResults([]);
        onMembersChange();
      } else {
        alert("Failed to add member");
      }
    } catch (error) {
      console.error("Failed to add member:", error);
      alert("Failed to add member");
    }
  };

  const removeMember = async (member: TeamMember) => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `${API_BASE_URL}/api/projects/${projectId}/members/${member.id}`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.ok) {
        setMemberToRemove(null);
        onMembersChange();
      } else {
        alert("Failed to remove member");
      }
    } catch (error) {
      console.error("Failed to remove member:", error);
      alert("Failed to remove member");
    }
  };

  const updateMemberRole = async (member: TeamMember, newRole: string) => {
    try {
      const token = localStorage.getItem("token");
      const response = await fetch(
        `${API_BASE_URL}/api/projects/${projectId}/members/${member.id}/role`,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ role: newRole }),
        }
      );

      if (response.ok) {
        onMembersChange();
      } else {
        alert("Failed to update member role");
      }
    } catch (error) {
      console.error("Failed to update member role:", error);
      alert("Failed to update member role");
    }
  };

  const getDisplayName = (member: TeamMember) => {
    return member.full_name || member.username;
  };

  const getInitials = (
    member: TeamMember | { username: string; full_name?: string | null }
  ) => {
    const name =
      "full_name" in member && member.full_name
        ? member.full_name
        : member.username;
    return name
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  };

  const getTimeAgo = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffInMs = now.getTime() - date.getTime();
    const diffInHours = Math.floor(diffInMs / 3600000);
    const diffInDays = Math.floor(diffInMs / 86400000);

    if (diffInHours < 1) return "Just now";
    if (diffInHours < 24) return `${diffInHours} hours ago`;
    if (diffInDays < 7) return `${diffInDays} days ago`;
    if (diffInDays < 30) return `${Math.floor(diffInDays / 7)} weeks ago`;
    return `${Math.floor(diffInDays / 30)} months ago`;
  };

  const currentUser =
    currentMember || members.find((m) => m.user_id === currentUserId);

  return (
    <>
      <motion.div
        ref={modalRef}
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -10 }}
        transition={{ type: "spring", damping: 25, stiffness: 300 }}
        className="absolute top-14 right-0 w-96 z-50"
      >
        {/* Glow effect */}
        <div className="absolute -inset-1 bg-gradient-to-r from-primary/30 via-accent/30 to-primary/30 rounded-2xl blur-2xl opacity-60" />

        {/* Main content */}
        <div className="relative bg-gradient-to-b from-card to-background border-2 border-primary/20 rounded-2xl shadow-2xl overflow-hidden">
          {/* Header with current user */}
          <div className="p-4 pb-3 border-b border-border/50">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Avatar className="h-10 w-10 ring-2 ring-primary/20">
                  <AvatarFallback className="bg-gradient-to-br from-primary to-accent text-white text-xs font-semibold">
                    {currentUser ? getInitials(currentUser) : "?"}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <h3 className="font-semibold text-sm">{currentUserName}</h3>
                  <p className="text-xs text-muted-foreground">(you)</p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={onClose}
                className="h-7 w-7 rounded-full hover:bg-white/10"
              >
                <X className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>

          {/* Search Section */}
          <div className="p-4 pb-3">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Find someone..."
                className="pl-9 h-9 text-sm bg-white/5 border-white/10 focus:border-primary/50 focus:ring-2 focus:ring-primary/20"
              />
              {isSearching && (
                <div className="absolute right-2.5 top-1/2 -translate-y-1/2">
                  <div className="h-3.5 w-3.5 border-2 border-primary border-t-transparent rounded-full animate-spin" />
                </div>
              )}
            </div>

            {/* Search Results */}
            <AnimatePresence>
              {searchResults.length > 0 && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  className="mt-2 overflow-hidden"
                >
                  <div className="bg-muted/30 border border-border/50 rounded-lg shadow-lg max-h-40 overflow-y-auto">
                    {searchResults.map((user) => (
                      <button
                        key={user.id}
                        onClick={() => addMember(user)}
                        className="w-full flex items-center gap-2.5 p-2.5 hover:bg-primary/10 transition-colors text-left border-b border-border/30 last:border-0"
                      >
                        <Avatar className="h-8 w-8">
                          <AvatarFallback className="bg-primary/20 text-primary text-xs">
                            {getInitials(user)}
                          </AvatarFallback>
                        </Avatar>
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-medium truncate">
                            {user.full_name || user.username}
                          </div>
                          <div className="text-xs text-muted-foreground truncate">
                            {user.email}
                          </div>
                        </div>
                        <UserPlus className="h-3.5 w-3.5 text-muted-foreground" />
                      </button>
                    ))}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Previously viewed section */}
          <div className="px-4 pb-4">
            <h4 className="text-xs text-muted-foreground mb-2.5">
              Previously viewed
            </h4>
            <div className="space-y-0.5 max-h-[350px] overflow-y-auto pr-1">
              {members.map((member) => (
                <motion.div
                  key={member.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="flex items-center gap-2.5 p-2 hover:bg-white/5 rounded-lg transition-colors group"
                >
                  <Avatar className="h-9 w-9">
                    <AvatarFallback
                      className={`text-xs font-medium ${
                        member.role === "owner"
                          ? "bg-yellow-500/20 text-yellow-500"
                          : "bg-primary/20 text-primary"
                      }`}
                    >
                      {getInitials(member)}
                    </AvatarFallback>
                  </Avatar>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="text-xs font-medium truncate">
                        {getDisplayName(member)}
                      </span>
                      {member.user_id === currentUserId && (
                        <span className="text-xs text-muted-foreground">
                          (you)
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {getTimeAgo(member.added_at)}
                    </div>
                  </div>

                  {canManageMembers && member.role !== "owner" ? (
                    <DropdownMenu
                      onOpenChange={(open) => setIsDropdownOpen(open)}
                    >
                      <DropdownMenuTrigger asChild>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-7 w-7 opacity-0 group-hover:opacity-100 transition-opacity"
                        >
                          <MoreVertical className="h-3.5 w-3.5" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onClick={() => updateMemberRole(member, "admin")}
                          disabled={member.role === "admin"}
                        >
                          <Shield className="mr-2 h-3.5 w-3.5" />
                          Make Admin
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={() => updateMemberRole(member, "member")}
                          disabled={member.role === "member"}
                        >
                          <UsersIcon className="mr-2 h-3.5 w-3.5" />
                          Make Member
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={() => updateMemberRole(member, "viewer")}
                          disabled={member.role === "viewer"}
                        >
                          <Eye className="mr-2 h-3.5 w-3.5" />
                          Make Viewer
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          onClick={() => setMemberToRemove(member)}
                          className="text-destructive focus:text-destructive"
                        >
                          <Trash2 className="mr-2 h-3.5 w-3.5" />
                          Remove
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  ) : member.role === "owner" ? (
                    <Badge
                      variant="outline"
                      className="text-xs capitalize bg-yellow-500/10 text-yellow-500 border-yellow-500/30 px-1.5 py-0.5"
                    >
                      <Crown className="h-2.5 w-2.5 mr-0.5" />
                      {member.role}
                    </Badge>
                  ) : null}
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </motion.div>

      {/* Remove Member Confirmation Dialog */}
      <AlertDialog
        open={!!memberToRemove}
        onOpenChange={(open) => !open && setMemberToRemove(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Team Member</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to remove{" "}
              {memberToRemove && getDisplayName(memberToRemove)} from this
              project? They will lose access to all project data.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => memberToRemove && removeMember(memberToRemove)}
              className="bg-destructive hover:bg-destructive/90"
            >
              Remove
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
