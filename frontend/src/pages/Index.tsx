import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { Plus, Search, LayoutGrid, List, Loader2, Filter } from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { ProjectCard } from "@/components/dashboard/ProjectCard";
import { CreateProjectModal } from "@/components/dashboard/CreateProjectModal";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/contexts/AuthContext";

const API_BASE_URL = "http://localhost:8000";

interface Project {
  id: number;
  name: string;
  description: string;
  owner_id: number;
  owner_username: string;
  status: string;
  created_at: string;
  updated_at: string;
  members: Array<{
    id: number;
    user_id: number;
    username: string;
    email: string;
    full_name: string | null;
    role: string;
    added_at: string;
  }>;
  sourcesCount: number;
}

const Index = () => {
  const { token, user } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string | null>(null);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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

  // 프로젝트 목록 불러오기
  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetchWithAuth(`${API_BASE_URL}/api/projects`);
      if (!response.ok) {
        throw new Error("Failed to fetch projects");
      }
      const data = await response.json();
      setProjects(data.projects);
    } catch (err) {
      console.error("Error fetching projects:", err);
      setError("프로젝트를 불러오는 데 실패했습니다.");
    } finally {
      setIsLoading(false);
    }
  };

  const filteredProjects = projects.filter((project) => {
    const matchesSearch =
      project.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      project.description.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesStatus = statusFilter ? project.status === statusFilter : true;

    return matchesSearch && matchesStatus;
  });

  const handleCreateProject = async (
    name: string,
    description: string,
    memberIds: number[]
  ) => {
    try {
      const response = await fetchWithAuth(`${API_BASE_URL}/api/projects`, {
        method: "POST",
        body: JSON.stringify({ name, description, member_ids: memberIds }),
      });

      if (!response.ok) {
        throw new Error("Failed to create project");
      }

      const newProject = await response.json();
      setProjects([newProject, ...projects]);
    } catch (err) {
      console.error("Error creating project:", err);
      alert("프로젝트 생성에 실패했습니다.");
    }
  };

  const handleDeleteProject = async (projectId: number) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}`,
        {
          method: "DELETE",
        }
      );

      if (!response.ok) {
        throw new Error("Failed to delete project");
      }

      setProjects(projects.filter((p) => p.id !== projectId));
    } catch (err) {
      console.error("Error deleting project:", err);
    }
  };

  const handleStatusChange = async (projectId: number, newStatus: string) => {
    try {
      const response = await fetchWithAuth(
        `${API_BASE_URL}/api/projects/${projectId}`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: newStatus }),
        }
      );

      if (!response.ok) {
        throw new Error("Failed to update project status");
      }

      const updatedProject = await response.json();
      setProjects(
        projects.map((p) => (p.id === projectId ? updatedProject : p))
      );
    } catch (err) {
      console.error("Error updating project status:", err);
      alert("프로젝트 상태 업데이트에 실패했습니다.");
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Background gradient */}
      <div className="fixed inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-primary/5 via-background to-background pointer-events-none" />

      <Navbar />

      <main className="relative pt-24 pb-12 px-6">
        <div className="max-w-7xl mx-auto">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-3xl font-bold mb-2">
              Welcome back,{" "}
              <span className="text-gradient">
                {user?.full_name || user?.username || "User"}
              </span>
            </h1>
            <p className="text-muted-foreground">
              Manage your knowledge bases and build intelligent AI assistants
            </p>
          </motion.div>

          {/* Actions bar */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="flex flex-col gap-4 mb-8"
          >
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
              <div className="relative flex-1 max-w-md">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Search projects..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10 bg-input/50"
                />
              </div>

              <div className="flex items-center gap-3">
                <div className="flex items-center rounded-lg border border-border bg-secondary/30 p-1">
                  <Button
                    variant={viewMode === "grid" ? "secondary" : "ghost"}
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => setViewMode("grid")}
                  >
                    <LayoutGrid className="h-4 w-4" />
                  </Button>
                  <Button
                    variant={viewMode === "list" ? "secondary" : "ghost"}
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => setViewMode("list")}
                  >
                    <List className="h-4 w-4" />
                  </Button>
                </div>

                <Button
                  variant="glow"
                  onClick={() => setIsCreateModalOpen(true)}
                >
                  <Plus className="h-4 w-4 mr-1.5" />
                  New Project
                </Button>
              </div>
            </div>

            {/* Status Filter */}
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm text-muted-foreground mr-2">
                Status:
              </span>
              <Badge
                variant={statusFilter === null ? "default" : "outline"}
                className="cursor-pointer hover:opacity-80 transition-opacity"
                onClick={() => setStatusFilter(null)}
              >
                All
              </Badge>
              <Badge
                variant={statusFilter === "draft" ? "default" : "outline"}
                className="cursor-pointer hover:opacity-80 transition-opacity bg-amber-100 text-amber-700 dark:bg-amber-900 dark:text-amber-300"
                onClick={() => setStatusFilter("draft")}
              >
                초안
              </Badge>
              <Badge
                variant={statusFilter === "active" ? "default" : "outline"}
                className="cursor-pointer hover:opacity-80 transition-opacity bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300"
                onClick={() => setStatusFilter("active")}
              >
                활성
              </Badge>
              <Badge
                variant={statusFilter === "archived" ? "default" : "outline"}
                className="cursor-pointer hover:opacity-80 transition-opacity bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400"
                onClick={() => setStatusFilter("archived")}
              >
                보관
              </Badge>
            </div>
          </motion.div>

          {/* Loading state */}
          {isLoading ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex flex-col items-center justify-center py-20 text-center"
            >
              <Loader2 className="h-10 w-10 animate-spin text-primary mb-4" />
              <p className="text-muted-foreground">Loading projects...</p>
            </motion.div>
          ) : error ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex flex-col items-center justify-center py-20 text-center"
            >
              <div className="h-20 w-20 rounded-full bg-destructive/10 flex items-center justify-center mb-4">
                <Search className="h-10 w-10 text-destructive" />
              </div>
              <h3 className="text-lg font-medium mb-2">Error</h3>
              <p className="text-muted-foreground mb-6">{error}</p>
              <Button variant="outline" onClick={fetchProjects}>
                Retry
              </Button>
            </motion.div>
          ) : filteredProjects.length === 0 ? (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex flex-col items-center justify-center py-20 text-center"
            >
              <div className="h-20 w-20 rounded-full bg-muted flex items-center justify-center mb-4">
                <Search className="h-10 w-10 text-muted-foreground" />
              </div>
              <h3 className="text-lg font-medium mb-2">No projects found</h3>
              <p className="text-muted-foreground mb-6">
                {searchQuery
                  ? "Try adjusting your search query"
                  : "Create your first project to get started"}
              </p>
              {!searchQuery && (
                <Button
                  variant="glow"
                  onClick={() => setIsCreateModalOpen(true)}
                >
                  <Plus className="h-4 w-4 mr-1.5" />
                  Create Project
                </Button>
              )}
            </motion.div>
          ) : (
            <div
              className={
                viewMode === "grid"
                  ? "grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
                  : "space-y-4"
              }
            >
              {filteredProjects.map((project, index) => (
                <ProjectCard
                  key={project.id}
                  {...project}
                  index={index}
                  onDelete={() => handleDeleteProject(project.id)}
                  onStatusChange={(newStatus) =>
                    handleStatusChange(project.id, newStatus)
                  }
                />
              ))}
            </div>
          )}
        </div>
      </main>

      <CreateProjectModal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        onCreate={handleCreateProject}
      />
    </div>
  );
};

export default Index;
