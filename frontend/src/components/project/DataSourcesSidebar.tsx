import { motion } from "framer-motion";
import {
  Plus,
  FileText,
  MessageSquare,
  Globe,
  MoreHorizontal,
  RefreshCw,
  Trash2,
  Settings,
} from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { SourceSettingsModal, SourceSettings } from "./SourceSettingsModal";
import { Badge } from "@/components/ui/badge";

export interface DataSource {
  id: string;
  type: "wiki" | "slack" | "file";
  title: string;
  url?: string;
  lastSynced: string;
  status: "ready" | "syncing" | "error";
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

interface DataSourcesSidebarProps {
  sources: DataSource[];
  onAddSource: () => void;
  onDeleteSource?: (sourceId: string) => void;
  onSyncSource?: (sourceId: string) => void;
  onUpdateSource?: (sourceId: string, settings: SourceSettings) => void;
  projectId?: string;
  projectMembers?: TeamMember[];
}

const sourceIcons = {
  wiki: Globe,
  slack: MessageSquare,
  file: FileText,
};

const statusLabels = {
  ready: "Ready",
  syncing: "Syncing...",
  error: "Error",
};

export function DataSourcesSidebar({
  sources,
  onAddSource,
  onDeleteSource,
  onSyncSource,
  onUpdateSource,
  projectId,
  projectMembers = [],
}: DataSourcesSidebarProps) {
  const [settingsSource, setSettingsSource] = useState<DataSource | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  const handleOpenSettings = (source: DataSource) => {
    setSettingsSource(source);
    setIsSettingsOpen(true);
  };

  const handleSaveSettings = (sourceId: string, settings: SourceSettings) => {
    onUpdateSource?.(sourceId, settings);
  };

  return (
    <div className="flex h-full flex-col border-r border-border/50 bg-sidebar">
      <div className="flex items-center justify-between px-4 border-b border-border/50 h-[57px]">
        <h2 className="font-semibold text-foreground text-sm">
          Connected Sources
        </h2>
        <Button
          variant="glow"
          size="sm"
          onClick={() => {
            console.log("Add button clicked!");
            onAddSource();
          }}
          className="gap-1 h-7 px-2 text-xs"
        >
          <Plus className="h-3.5 w-3.5" />
          Add
        </Button>
      </div>

      <ScrollArea className="flex-1">
        <div className="p-3 space-y-2">
          {sources.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <div className="h-12 w-12 rounded-full bg-muted flex items-center justify-center mb-3">
                <FileText className="h-6 w-6 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                No data sources yet. Add your first source to start building
                your knowledge base.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  console.log("Add Data Source button clicked (empty state)!");
                  onAddSource();
                }}
              >
                <Plus className="h-4 w-4 mr-1.5" />
                Add Data Source
              </Button>
            </div>
          ) : (
            sources.map((source, index) => {
              const Icon = sourceIcons[source.type];
              return (
                <motion.div
                  key={source.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                  className="group glass-panel p-3 hover:bg-sidebar-accent/50 transition-colors"
                >
                  <div className="flex items-start justify-between gap-2">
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
                          className="h-7 w-7 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                        >
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onClick={() => onSyncSource?.(source.id)}
                        >
                          <RefreshCw className="mr-2 h-4 w-4" />
                          Refresh
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={() => handleOpenSettings(source)}
                        >
                          <Settings className="mr-2 h-4 w-4" />
                          Settings
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          className="text-destructive focus:text-destructive"
                          onClick={() => onDeleteSource?.(source.id)}
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Remove
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </motion.div>
              );
            })
          )}
        </div>
      </ScrollArea>

      {/* Settings Modal */}
      <SourceSettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        source={settingsSource}
        onSave={handleSaveSettings}
        projectId={projectId || ""}
        projectMembers={projectMembers}
      />
    </div>
  );
}
