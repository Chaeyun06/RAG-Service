import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { Clock, Database, MessageSquare, Users, MoreHorizontal, Settings, Trash2 } from "lucide-react";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useState } from "react";

interface TeamMember {
  id: number;
  user_id: number;
  username: string;
  email: string;
  full_name: string | null;
  role: string;
  added_at: string;
}

interface ProjectCardProps {
  id: number;
  name: string;
  description: string;
  sourcesCount: number;
  updated_at: string;
  status: string;
  members: TeamMember[];
  index: number;
  onDelete?: () => void;
  onStatusChange?: (status: string) => void;
}

export function ProjectCard({
  id,
  name,
  description,
  sourcesCount,
  updated_at,
  status,
  members,
  index,
  onDelete,
  onStatusChange,
}: ProjectCardProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  const handleDelete = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (onDelete) {
      onDelete();
    }
  };

  const handleStatusClick = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    // 상태 순환: draft → active → archived → draft
    let nextStatus: string;
    switch (status) {
      case "draft":
        nextStatus = "active";
        break;
      case "active":
        nextStatus = "archived";
        break;
      case "archived":
        nextStatus = "draft";
        break;
      default:
        nextStatus = "active";
    }
    
    if (onStatusChange) {
      onStatusChange(nextStatus);
    }
  };

  const getStatusConfig = (status: string) => {
    switch (status) {
      case "draft":
        return {
          label: "초안",
          variant: "secondary" as const,
          className: "bg-amber-100 text-amber-700 dark:bg-amber-900 dark:text-amber-300",
        };
      case "active":
        return {
          label: "활성",
          variant: "default" as const,
          className: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300",
        };
      case "archived":
        return {
          label: "보관",
          variant: "outline" as const,
          className: "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400",
        };
      default:
        return {
          label: "활성",
          variant: "default" as const,
          className: "bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300",
        };
    }
  };

  const statusConfig = getStatusConfig(status);

  const getDisplayName = (member: TeamMember) => {
    return member.full_name || member.username;
  };

  const getInitials = (member: TeamMember) => {
    const name = getDisplayName(member);
    return name
      .split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffInMs = now.getTime() - date.getTime();
    const diffInMins = Math.floor(diffInMs / 60000);
    
    if (diffInMins < 1) return "Just now";
    if (diffInMins < 60) return `${diffInMins}m ago`;
    if (diffInMins < 1440) return `${Math.floor(diffInMins / 60)}h ago`;
    return `${Math.floor(diffInMins / 1440)}d ago`;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.1, duration: 0.4 }}
      whileHover={{ y: -4 }}
      className="group relative"
    >
      <Link to={`/project/${id}`}>
        <div className="glass-card p-5 transition-all duration-300 hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5">
          <div className="flex items-start justify-between mb-3">
            <div className="flex items-center gap-3 flex-1">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10 border border-primary/20">
                <Database className="h-5 w-5 text-primary" />
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-foreground group-hover:text-primary transition-colors mb-1">
                  {name}
                </h3>
                <p className="text-sm text-muted-foreground line-clamp-1">
                  {description}
                </p>
              </div>
            </div>

            <div className="relative w-32 h-8 overflow-hidden flex items-center justify-end">
              <Badge 
                onClick={handleStatusClick}
                className={`${statusConfig.className} cursor-pointer hover:opacity-80 transition-all duration-200 text-xs absolute right-0 whitespace-nowrap ${isMenuOpen ? '-translate-x-12' : 'group-hover:-translate-x-12'}`}
              >
                {statusConfig.label}
              </Badge>
              
              <DropdownMenu onOpenChange={setIsMenuOpen}>
                <DropdownMenuTrigger asChild onClick={(e) => e.preventDefault()}>
                  <Button 
                    variant="ghost" 
                    size="icon" 
                    className={`h-8 w-8 absolute -right-8 transition-all duration-200 ${isMenuOpen ? 'opacity-100 right-0' : 'opacity-0 group-hover:opacity-100 group-hover:right-0'}`}
                  >
                    <MoreHorizontal className="h-4 w-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem>
                    <Settings className="mr-2 h-4 w-4" />
                    Settings
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem 
                    className="text-destructive focus:text-destructive"
                    onClick={handleDelete}
                  >
                    <Trash2 className="mr-2 h-4 w-4" />
                    Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>

          <div className="mt-5 flex items-center justify-between">
            <div className="flex items-center gap-4 text-sm text-muted-foreground">
              <div className="flex items-center gap-1.5">
                <MessageSquare className="h-4 w-4" />
                <span>{sourcesCount} sources</span>
              </div>
              <div className="flex items-center gap-1.5">
                <Clock className="h-4 w-4" />
                <span>{formatDate(updated_at)}</span>
              </div>
            </div>

            <div className="flex items-center">
              <div className="flex -space-x-2">
                {members.slice(0, 3).map((member) => (
                  <Avatar key={member.id} className="h-7 w-7 border-2 border-card">
                    <AvatarImage src={`https://api.dicebear.com/7.x/avataaars/svg?seed=${member.username}`} />
                    <AvatarFallback className="text-xs bg-secondary">
                      {getInitials(member)}
                    </AvatarFallback>
                  </Avatar>
                ))}
                {members.length > 3 && (
                  <div className="flex h-7 w-7 items-center justify-center rounded-full border-2 border-card bg-secondary text-xs font-medium">
                    +{members.length - 3}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </Link>
    </motion.div>
  );
}
