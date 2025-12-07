import { motion, AnimatePresence } from "framer-motion";
import {
  ExternalLink,
  FileText,
  MessageSquare,
  Globe,
  ChevronDown,
  ChevronUp,
  Sparkles,
  Loader2,
  X,
} from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export interface SourceCitation {
  id: string;
  type: "wiki" | "slack" | "file";
  title: string;
  excerpt: string;
  relevance: number;
  url?: string;
  relatedAnswer?: string; // 질문에 대한 관련 답변 부분
}

export interface FullSourceContent {
  id: string;
  type: "wiki" | "slack" | "file";
  title: string;
  url: string;
  full_text: string;
  chunk_count: number;
}

interface SourcesPanelProps {
  sources: SourceCitation[];
  activeSourceId?: string;
  onSourceClick?: (sourceId: string) => void;
  currentAnswer?: string; // 현재 답변 텍스트
  fullSourceContent?: FullSourceContent | null; // 전체 소스 컨텐츠
  isLoadingFullContent?: boolean;
}

const sourceIcons = {
  wiki: Globe,
  slack: MessageSquare,
  file: FileText,
};

const sourceLabels = {
  wiki: "Wiki",
  slack: "Slack",
  file: "Document",
};

export function SourcesPanel({
  sources,
  activeSourceId,
  onSourceClick,
  currentAnswer,
  fullSourceContent,
  isLoadingFullContent = false,
}: SourcesPanelProps) {
  const [expandedSources, setExpandedSources] = useState<Set<string>>(
    new Set()
  );

  const toggleExpand = (sourceId: string) => {
    setExpandedSources((prev) => {
      const next = new Set(prev);
      if (next.has(sourceId)) {
        next.delete(sourceId);
      } else {
        next.add(sourceId);
      }
      return next;
    });
  };

  // 답변에서 소스와 관련된 부분 추출
  const extractRelatedAnswer = (source: SourceCitation): string => {
    if (!currentAnswer) return source.excerpt;

    // 답변에서 bold(**text**) 처리된 부분 추출
    const boldMatches = currentAnswer.match(/\*\*([^*]+)\*\*/g);

    if (!boldMatches || boldMatches.length === 0) {
      return source.excerpt;
    }

    // bold 텍스트들을 excerpt에서 찾기
    const relatedParts: string[] = [];
    const excerptLower = source.excerpt.toLowerCase();

    for (const boldText of boldMatches) {
      const cleanText = boldText.replace(/\*\*/g, "").trim();
      if (excerptLower.includes(cleanText.toLowerCase())) {
        // excerpt에서 해당 텍스트 주변 컨텍스트 추출
        const index = excerptLower.indexOf(cleanText.toLowerCase());
        const start = Math.max(0, index - 50);
        const end = Math.min(
          source.excerpt.length,
          index + cleanText.length + 50
        );
        let context = source.excerpt.substring(start, end);

        if (start > 0) context = "..." + context;
        if (end < source.excerpt.length) context = context + "...";

        relatedParts.push(context);
      }
    }

    // 관련 부분이 있으면 반환, 없으면 기본 excerpt
    return relatedParts.length > 0 ? relatedParts.join(" | ") : source.excerpt;
  };

  return (
    <div className="flex h-full flex-col border-l border-border/50 bg-sidebar overflow-hidden">
      <div className="flex items-center justify-between px-4 border-b border-border/50 h-[57px] flex-shrink-0">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4.5 w-4.5 text-primary" />
          <h2 className="font-semibold text-foreground text-sm">
            {fullSourceContent ? "Source Content" : "Answer Sources"}
          </h2>
        </div>
        {fullSourceContent ? (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onSourceClick?.(fullSourceContent.id)}
            className="h-7 px-2 text-xs"
          >
            <X className="h-3.5 w-3.5 mr-1" />
            Close
          </Button>
        ) : sources.length > 0 ? (
          <Badge variant="secondary" className="text-xs">
            {sources.length}
          </Badge>
        ) : null}
      </div>

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="p-3 space-y-3 min-h-0">
          {/* 우선순위 1: 좌측 데이터 소스 클릭 시 전체 원문 표시 */}
          {fullSourceContent ? (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-panel"
            >
              <div className="p-4 space-y-4">
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-primary/10 border border-primary/20">
                    {fullSourceContent.type === "wiki" && (
                      <Globe className="h-5 w-5 text-primary" />
                    )}
                    {fullSourceContent.type === "slack" && (
                      <MessageSquare className="h-5 w-5 text-primary" />
                    )}
                    {fullSourceContent.type === "file" && (
                      <FileText className="h-5 w-5 text-primary" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-base font-semibold text-foreground mb-1 break-words">
                      {fullSourceContent.title}
                    </h3>
                    <Badge
                      variant="secondary"
                      className="text-xs bg-primary/20 text-primary border-primary/30"
                    >
                      {sourceLabels[fullSourceContent.type]}
                    </Badge>
                  </div>
                </div>

                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>{fullSourceContent.chunk_count} chunks</span>
                </div>

                {fullSourceContent.url && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="w-full"
                    onClick={() => window.open(fullSourceContent.url, "_blank")}
                  >
                    <ExternalLink className="h-3.5 w-3.5 mr-2" />
                    Open Source
                  </Button>
                )}

                <div className="border-t border-border/50 pt-4">
                  <p className="text-xs font-medium text-muted-foreground mb-2">
                    Full Content:
                  </p>
                  <div
                    className="rounded-md bg-muted/30 border border-border/30"
                    style={{
                      height: "calc(100vh - 420px)",
                      minHeight: "300px",
                      overflow: "auto",
                    }}
                  >
                    <div className="p-4">
                      <div
                        className="text-sm text-foreground leading-relaxed"
                        style={{
                          whiteSpace: "pre-wrap",
                          wordBreak: "break-word",
                          overflowWrap: "break-word",
                          maxWidth: "100%",
                        }}
                      >
                        {fullSourceContent.full_text}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          ) : isLoadingFullContent ? (
            /* 로딩 중 */
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-primary mb-3" />
              <p className="text-sm text-muted-foreground">
                Loading source content...
              </p>
            </div>
          ) : sources.length === 0 ? (
            /* 우선순위 2: 답변 출처(Citations)가 없을 때 빈 상태 표시 */
            <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
              <div className="h-12 w-12 rounded-full bg-muted flex items-center justify-center mb-3">
                <Sparkles className="h-6 w-6 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground">
                Ask a question to see the sources and references for the answer.
              </p>
            </div>
          ) : (
            /* 우선순위 2: 채팅 답변의 출처(Citations) 표시 */
            <div className="space-y-3">
              <AnimatePresence>
                {sources.map((source, index) => {
                  const Icon = sourceIcons[source.type];
                  const isExpanded = expandedSources.has(source.id);
                  const isActive = activeSourceId === source.id;

                  return (
                    <motion.div
                      key={source.id}
                      initial={{ opacity: 0, x: 20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.05 }}
                      className={cn(
                        "glass-panel overflow-hidden transition-all duration-200 mb-3 last:mb-0",
                        isActive && "ring-1 ring-primary/50"
                      )}
                    >
                      <button
                        onClick={() => {
                          toggleExpand(source.id);
                          onSourceClick?.(source.id);
                        }}
                        className="w-full p-3 text-left hover:bg-sidebar-accent/50 transition-colors"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-start gap-3 min-w-0">
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary/10 border border-primary/20">
                              <Icon className="h-4 w-4 text-primary" />
                            </div>
                            <div className="min-w-0">
                              <div className="flex items-center gap-2 mb-1">
                                <Badge
                                  variant="secondary"
                                  className="text-xs bg-primary/20 text-primary border-primary/30 hover:bg-primary/30"
                                >
                                  {sourceLabels[source.type]}
                                </Badge>
                              </div>
                              <p className="text-sm font-medium text-foreground truncate">
                                {source.title}
                              </p>
                            </div>
                          </div>
                          {isExpanded ? (
                            <ChevronUp className="h-4 w-4 shrink-0 text-muted-foreground" />
                          ) : (
                            <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />
                          )}
                        </div>
                      </button>

                      <AnimatePresence>
                        {isExpanded && (
                          <motion.div
                            initial={{ height: 0, opacity: 0 }}
                            animate={{ height: "auto", opacity: 1 }}
                            exit={{ height: 0, opacity: 0 }}
                            transition={{ duration: 0.2 }}
                            className="overflow-hidden"
                          >
                            <div className="px-3 pb-3 pt-0">
                              <div className="rounded-md bg-muted/50 p-3 text-sm text-muted-foreground space-y-3 max-w-full">
                                {/* 답변 관련 부분 표시 */}
                                {currentAnswer && (
                                  <div className="border-l-2 border-primary pl-3">
                                    <p className="text-xs font-medium text-primary mb-1">
                                      Related Answer:
                                    </p>
                                    <p className="text-foreground/80 whitespace-pre-wrap break-words">
                                      {extractRelatedAnswer(source)}
                                    </p>
                                  </div>
                                )}

                                {/* 원본 excerpt */}
                                <div>
                                  <p className="text-xs font-medium mb-1">
                                    Full Excerpt:
                                  </p>
                                  <p className="italic whitespace-pre-wrap break-words">
                                    "{source.excerpt}"
                                  </p>
                                </div>
                              </div>
                              <div className="flex items-center justify-between mt-3">
                                <div className="flex items-center gap-2">
                                  <span className="text-xs text-muted-foreground">
                                    Relevance:
                                  </span>
                                  <div className="h-1.5 w-16 rounded-full bg-muted overflow-hidden">
                                    <div
                                      className="h-full bg-primary rounded-full"
                                      style={{ width: `${source.relevance}%` }}
                                    />
                                  </div>
                                  <span className="text-xs text-muted-foreground">
                                    {source.relevance}%
                                  </span>
                                </div>
                                {source.url && (
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 text-xs"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      window.open(source.url, "_blank");
                                    }}
                                  >
                                    <ExternalLink className="h-3 w-3 mr-1" />
                                    Open
                                  </Button>
                                )}
                              </div>
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </motion.div>
                  );
                })}
              </AnimatePresence>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
