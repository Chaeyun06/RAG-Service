import { useState, useEffect } from "react";
import { Search, X, UserPlus, Check } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { motion, AnimatePresence } from "framer-motion";

interface User {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
}

interface SelectedMember {
  id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: string;
}

interface TeamMemberSelectorProps {
  selectedMembers: SelectedMember[];
  onMembersChange: (members: SelectedMember[]) => void;
}

export function TeamMemberSelector({
  selectedMembers,
  onMembersChange,
}: TeamMemberSelectorProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<User[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showResults, setShowResults] = useState(false);

  // 사용자 검색
  useEffect(() => {
    const searchUsers = async () => {
      if (searchQuery.length < 2) {
        setSearchResults([]);
        setShowResults(false);
        return;
      }

      setIsSearching(true);
      try {
        const token = localStorage.getItem("token");
        const response = await fetch(
          `http://localhost:8000/api/users/search?query=${encodeURIComponent(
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
          setSearchResults(data.users || []);
          setShowResults(true);
        }
      } catch (error) {
        console.error("Failed to search users:", error);
      } finally {
        setIsSearching(false);
      }
    };

    const debounce = setTimeout(searchUsers, 300);
    return () => clearTimeout(debounce);
  }, [searchQuery]);

  const addMember = (user: User) => {
    // 이미 추가된 멤버인지 확인
    if (selectedMembers.some((m) => m.id === user.id)) {
      return;
    }

    const newMember: SelectedMember = {
      ...user,
      role: "member",
    };

    onMembersChange([...selectedMembers, newMember]);
    setSearchQuery("");
    setSearchResults([]);
    setShowResults(false);
  };

  const removeMember = (memberId: number) => {
    onMembersChange(selectedMembers.filter((m) => m.id !== memberId));
  };

  const getInitials = (user: User) => {
    if (user.full_name) {
      return user.full_name
        .split(" ")
        .map((n) => n[0])
        .join("")
        .toUpperCase()
        .slice(0, 2);
    }
    return user.username.slice(0, 2).toUpperCase();
  };

  const getDisplayName = (user: User) => {
    return user.full_name || user.username;
  };

  return (
    <div className="space-y-4">
      {/* Search Input */}
      <div className="relative">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="이름 또는 이메일로 검색..."
            className="pl-9 bg-white/5 border-white/10 focus:border-primary/50"
          />
          {isSearching && (
            <div className="absolute right-3 top-1/2 -translate-y-1/2">
              <div className="h-4 w-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            </div>
          )}
        </div>

        {/* Search Results Dropdown */}
        <AnimatePresence>
          {showResults && searchResults.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="absolute z-10 mt-2 w-full bg-card border border-white/10 rounded-lg shadow-lg overflow-hidden"
            >
              {searchResults.map((user) => {
                const isSelected = selectedMembers.some((m) => m.id === user.id);
                return (
                  <button
                    key={user.id}
                    onClick={() => !isSelected && addMember(user)}
                    disabled={isSelected}
                    className={`w-full flex items-center gap-3 p-3 hover:bg-white/5 transition-colors ${
                      isSelected ? "opacity-50 cursor-not-allowed" : ""
                    }`}
                  >
                    <Avatar className="h-10 w-10">
                      <AvatarFallback className="bg-primary/20 text-primary text-sm">
                        {getInitials(user)}
                      </AvatarFallback>
                    </Avatar>
                    <div className="flex-1 text-left">
                      <div className="font-medium">{getDisplayName(user)}</div>
                      <div className="text-sm text-muted-foreground">
                        {user.email}
                      </div>
                    </div>
                    {isSelected && (
                      <Check className="h-5 w-5 text-primary" />
                    )}
                  </button>
                );
              })}
            </motion.div>
          )}
        </AnimatePresence>

        {/* No Results */}
        {showResults && searchQuery.length >= 2 && searchResults.length === 0 && !isSearching && (
          <div className="absolute z-10 mt-2 w-full bg-card border border-white/10 rounded-lg shadow-lg p-4 text-center text-muted-foreground">
            검색 결과가 없습니다
          </div>
        )}
      </div>

      {/* Selected Members */}
      {selectedMembers.length > 0 && (
        <div className="space-y-2">
          <div className="text-sm font-medium text-foreground/80">
            선택된 팀 멤버 ({selectedMembers.length})
          </div>
          <div className="space-y-2">
            <AnimatePresence>
              {selectedMembers.map((member) => (
                <motion.div
                  key={member.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  className="flex items-center gap-3 p-3 bg-white/5 border border-white/10 rounded-lg"
                >
                  <Avatar className="h-10 w-10">
                    <AvatarFallback className="bg-primary/20 text-primary text-sm">
                      {getInitials(member)}
                    </AvatarFallback>
                  </Avatar>
                  <div className="flex-1">
                    <div className="font-medium">{getDisplayName(member)}</div>
                    <div className="text-sm text-muted-foreground">
                      {member.email}
                    </div>
                  </div>
                  <Badge variant="secondary" className="capitalize">
                    {member.role}
                  </Badge>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => removeMember(member.id)}
                    className="h-8 w-8 hover:bg-destructive/10 hover:text-destructive"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </div>
      )}

      {/* Empty State */}
      {selectedMembers.length === 0 && (
        <div className="text-center py-8 text-muted-foreground">
          <UserPlus className="h-12 w-12 mx-auto mb-3 opacity-50" />
          <p className="text-sm">
            팀 멤버를 검색하여 프로젝트에 초대하세요
          </p>
        </div>
      )}
    </div>
  );
}

