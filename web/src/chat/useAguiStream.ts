import { useCallback, useEffect, useState } from "react";
import type { A2UISurface } from "../a2ui/types";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  toolCalls?: string[];
  surface?: A2UISurface;
}

export interface ChatSessionItem {
  session_id: string;
  title: string;
  portfolio_year: number;
  created_at: string;
  updated_at: string;
  message_count: number;
}

function makeUuid(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `sess-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

export function useAguiStream(year: number = 2026) {
  const [sessionId, setSessionId] = useState<string>(() => makeUuid());
  const [sessions, setSessions] = useState<ChatSessionItem[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [agentMode, setAgentMode] = useState<string>("ready");

  const refreshSessions = useCallback(async () => {
    try {
      const res = await fetch("/api/chat/sessions");
      if (!res.ok) return;
      const data = await res.json();
      setSessions(data.sessions ?? []);
    } catch {
      // ignore transient network errors
    }
  }, []);

  useEffect(() => {
    refreshSessions();
  }, [refreshSessions]);

  const startNewSession = useCallback(() => {
    if (isStreaming) return;
    setSessionId(makeUuid());
    setMessages([]);
    setAgentMode("ready");
  }, [isStreaming]);

  const loadSession = useCallback(
    async (sid: string) => {
      if (isStreaming) return;
      const res = await fetch(`/api/chat/sessions/${encodeURIComponent(sid)}/messages`);
      if (!res.ok) return;
      const data = await res.json();
      const loaded: ChatMessage[] = (data.messages ?? []).map(
        (m: {
          message_id: string;
          role: "user" | "assistant";
          content: string;
          tool_calls?: string[];
          a2ui_surface?: A2UISurface | null;
        }) => ({
          id: m.message_id,
          role: m.role,
          text: m.content,
          toolCalls: m.tool_calls ?? [],
          surface: m.a2ui_surface ?? undefined,
        })
      );
      setSessionId(sid);
      setMessages(loaded);
    },
    [isStreaming]
  );

  const deleteSession = useCallback(
    async (sid: string) => {
      await fetch(`/api/chat/sessions/${encodeURIComponent(sid)}`, { method: "DELETE" });
      if (sid === sessionId) {
        setSessionId(makeUuid());
        setMessages([]);
      }
      refreshSessions();
    },
    [refreshSessions, sessionId]
  );

  const sendMessage = useCallback(
    async (prompt: string) => {
      if (!prompt.trim() || isStreaming) return;
      const userMsg: ChatMessage = { id: `u-${Date.now()}`, role: "user", text: prompt };
      const assistantId = `a-${Date.now()}`;
      setMessages((prev) => [
        ...prev,
        userMsg,
        { id: assistantId, role: "assistant", text: "", toolCalls: [] },
      ]);
      setIsStreaming(true);

      try {
        const res = await fetch("/api/agent/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt, year, thread_id: sessionId }),
        });

        if (!res.body) throw new Error("No response stream");
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n\n");
          buffer = lines.pop() ?? "";

          for (const block of lines) {
            for (const line of block.split("\n")) {
              if (!line.startsWith("data: ")) continue;
              const event = JSON.parse(line.slice(6));

              if (event.type === "TOOL_CALL_START") {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? { ...m, toolCalls: [...(m.toolCalls ?? []), event.toolCallName] }
                      : m
                  )
                );
              } else if (event.type === "TEXT_MESSAGE_CONTENT") {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId ? { ...m, text: m.text + event.delta } : m
                  )
                );
              } else if (event.type === "CUSTOM" && event.name === "a2ui") {
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId ? { ...m, surface: event.value as A2UISurface } : m
                  )
                );
              } else if (event.type === "STATE_SNAPSHOT" && event.snapshot?.agent_mode) {
                setAgentMode(String(event.snapshot.agent_mode));
              }
            }
          }
        }
        refreshSessions();
      } catch (err) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, text: `Error: ${String(err)}` } : m
          )
        );
      } finally {
        setIsStreaming(false);
      }
    },
    [isStreaming, refreshSessions, sessionId, year]
  );

  return {
    sessionId,
    sessions,
    messages,
    isStreaming,
    agentMode,
    sendMessage,
    startNewSession,
    loadSession,
    deleteSession,
  };
}
