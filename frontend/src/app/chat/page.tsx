"use client";

import Navbar from "@/components/Navbar";
import { Send, Loader2 } from "lucide-react";
import { Suspense, useEffect, useRef, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { analyzeRepository, askQuestion, RequestError } from "@/lib/api";
import { useApiKey } from "@/context/ApiKeyContext";
import { toast } from "sonner";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Message {
  id: string;
  content: string;
  role: "user" | "assistant";
}

interface Snapshot {
  id: string;
  owner: string;
  repo: string;
  provider: string;
  collection: string;
}

function ChatContent() {
  const params = useSearchParams();
  const owner = params.get("owner") ?? "";
  const repo = params.get("repo") ?? "";

  return (
    <RepositoryChat
      key={JSON.stringify([owner, repo])}
      initialOwner={owner}
      initialRepo={repo}
    />
  );
}

function RepositoryChat({
  initialOwner,
  initialRepo,
}: {
  initialOwner: string;
  initialRepo: string;
}) {
  const { credentials: storedApi } = useApiKey();
  const [repoOwner, setRepoOwner] = useState(initialOwner);
  const [repoName, setRepoName] = useState(initialRepo);
  const [indexedSnapshot, setIndexedSnapshot] = useState<Snapshot | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "Welcome to RepoGinie 🧞‍♂️ Choose a repository and select **Analyze Repository** to start.",
    },
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const nextId = useRef(0);
  const busy = isAnalyzing || isLoading;
  const owner = repoOwner.trim();
  const repo = repoName.trim();
  const isRepositoryIndexed =
    indexedSnapshot !== null &&
    indexedSnapshot.owner === owner &&
    indexedSnapshot.repo === repo &&
    indexedSnapshot.provider === storedApi?.embedProvider;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  function addMessage(role: Message["role"], content: string) {
    const message = { id: String(++nextId.current), role, content };
    setMessages((prev) => [...prev, message]);
  }

  async function handleAnalyzeRepository() {
    if (busy) return;

    if (!owner || !repo) {
      toast.warning("Enter a repository owner and name.");
      return;
    }

    if (!storedApi) {
      toast.warning("Configure an API key in the navbar first.");
      return;
    }

    setIsAnalyzing(true);


    try {
      const response = await analyzeRepository({
        owner,
        repo,
        provider: storedApi.embedProvider,
        api_key: storedApi.embedKey,
      });

      if (!response.snapshot_id?.trim()) {
        toast.error("The backend returned no snapshot ID. Check the /analyze response.");
        return;
      }

      setIndexedSnapshot({
        id: response.snapshot_id,
        owner,
        repo,
        provider: storedApi.embedProvider,
        collection: response.collection_name,
      });

      setMessages([
        {
          id: "indexed",
          role: "assistant",
          content: `Indexed **${owner}/${repo}** with **${response.chunks_indexed} chunks**. What would you like to know?`,
        },
      ]);
      toast.success("Repository indexed successfully.");
    } catch {
      toast.error("Analysis failed. Check repository access, provider settings and backend availability.");
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = input.trim();
    if (!question || busy) return;

    if (!storedApi) {
      toast.warning("Configure an API key in the navbar first.");
      return;
    }

    if (!indexedSnapshot || !isRepositoryIndexed) {
      toast.warning("Analyze this repository with the selected provider first.");
      return;
    }

    addMessage("user", question);
    setInput("");
    setIsLoading(true);

    try {
      const response = await askQuestion({
        owner: indexedSnapshot.owner,
        repo: indexedSnapshot.repo,
        snapshot_id: indexedSnapshot.id,
        collection_name: indexedSnapshot.collection,
        question,
        provider: storedApi.provider,
        model: storedApi.model,
        api_key: storedApi.apiKey,
        embed_provider: storedApi.embedProvider,
        embed_api_key: storedApi.embedKey,
      });

      addMessage("assistant", response.answer);
    } catch (error) {
      addMessage("assistant", error instanceof RequestError ? error.message : "Could not reach the backend or read its response.");
      setInput(question);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="w-full h-dvh bg-gradient-to-b from-black via-neutral-950 to-black flex flex-col">
      <Navbar />

      <div className="flex flex-1 min-h-0 flex-col-reverse lg:flex-row overflow-hidden pt-20">
        {/* Chat Area */}
        <div className="flex-1 min-w-0 min-h-0 flex flex-col">
          {/* Messages Container */}
          <div className="flex-1 overflow-y-auto px-4 py-8 space-y-6 max-w-4xl mx-auto w-full">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${message.role === "user" ? "justify-end" : "justify-start"
                  }`}
              >
                <div
                  className={`min-w-0 max-w-2xl break-words px-6 py-4 rounded-2xl ${message.role === "user"
                    ? "bg-zinc-800 text-white"
                    : "bg-neutral-900 border border-neutral-800 text-neutral-100"
                    }`}
                >
                  {message.role === "user" ? (
                    <p className="leading-relaxed text-sm md:text-base">
                      {message.content}
                    </p>
                  ) : (
                    <div
                      className="prose prose-invert prose-sm md:prose-base max-w-none
                      prose-headings:text-white prose-headings:font-semibold
                      prose-h1:text-lg prose-h2:text-base prose-h3:text-sm
                      prose-p:text-neutral-200 prose-p:leading-relaxed prose-p:my-2
                      prose-strong:text-white prose-strong:font-semibold
                      prose-em:text-neutral-300
                      prose-code:text-blue-300 prose-code:bg-neutral-800 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:text-xs prose-code:font-mono prose-code:before:content-none prose-code:after:content-none
                      prose-pre:bg-neutral-800 prose-pre:border prose-pre:border-neutral-700 prose-pre:rounded-lg prose-pre:p-4 prose-pre:my-3 prose-pre:overflow-x-auto
                      prose-pre:text-xs
                      prose-ul:my-2 prose-ul:space-y-1 prose-li:text-neutral-200 prose-li:my-0
                      prose-ol:my-2 prose-ol:space-y-1
                      prose-blockquote:border-l-blue-500 prose-blockquote:text-neutral-400 prose-blockquote:my-2
                      prose-hr:border-neutral-700
                      prose-a:text-blue-400 prose-a:no-underline hover:prose-a:underline
                      prose-table:text-sm prose-th:text-neutral-300 prose-td:text-neutral-300
                    "
                    >
                      <ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml disallowedElements={["img"]}>
                        {message.content}
                      </ReactMarkdown>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-neutral-900 border border-neutral-800 rounded-2xl px-6 py-4 flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-neutral-400" />
                  <span className="text-sm text-neutral-400">Thinking...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="border-t border-neutral-800 bg-black/50 backdrop-blur-md p-4">
            <div className="max-w-4xl mx-auto">
              <form onSubmit={handleSendMessage} className="flex gap-3">
                <input
                  aria-label="Question about the repository"
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Ask a question about this repository..."
                  disabled={busy}
                  className="min-w-0 flex-1 px-6 py-3 bg-neutral-900 border border-neutral-800 rounded-lg text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                />
                <button
                  type="submit"
                  disabled={busy || !input.trim()}
                  className="px-6 py-3 bg-zinc-800 hover:bg-zinc-700 text-white rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                  <Send className="w-4 h-4" />
                  <span className="hidden sm:inline">Send</span>
                </button>
              </form>
            </div>
          </div>
        </div>

        {/* Sidebar - Repository Info */}
        <div className="flex max-h-[38dvh] overflow-y-auto lg:max-h-none lg:w-80 border-l border-neutral-800 bg-black/50 flex-col">
          <div className="hidden lg:block p-6 border-b border-neutral-800">
            <h3 className="text-lg font-semibold text-white mb-2">
              Repository Info
            </h3>
            <p className="text-sm text-neutral-500">
              Connected repository details
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 p-3 lg:flex lg:flex-col lg:gap-6 lg:p-6">
            <div>
              <label htmlFor="repoOwner" className="text-xs font-semibold text-neutral-400 uppercase">
                Repository Owner
              </label>
              <input
                type="text"
                id="repoOwner"
                value={repoOwner}
                onChange={(e) => setRepoOwner(e.target.value)}
                placeholder="e.g., facebook"
                className="w-full mt-2 px-4 py-2 bg-neutral-900 border border-neutral-800 rounded-lg text-white placeholder-neutral-500 text-sm focus:outline-none focus:border-blue-500 transition-colors"
                disabled={busy}
              />
            </div>

            <div>
              <label htmlFor="repoName" className="text-xs font-semibold text-neutral-400 uppercase">
                Repository Name
              </label>
              <input
                type="text"
                id="repoName"
                value={repoName}
                onChange={(e) => setRepoName(e.target.value)}
                placeholder="e.g., react"
                className="w-full mt-2 px-4 py-2 bg-neutral-900 border border-neutral-800 rounded-lg text-white placeholder-neutral-500 text-sm focus:outline-none focus:border-blue-500 transition-colors"
                disabled={busy}
              />
            </div>

            <button
              onClick={handleAnalyzeRepository}
              disabled={busy || !owner || !repo}
              className="w-full py-2 mt-4 text-sm bg-zinc-800 hover:bg-zinc-700 text-white rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {isAnalyzing && <Loader2 className="w-4 h-4 animate-spin" />}
              {isAnalyzing ? "Analyzing..." : "Analyze Repository"}
            </button>

            <div>
              <label className="text-xs font-semibold text-neutral-400 uppercase">
                Indexing Status
              </label>
              <div className="mt-2 flex items-center gap-2">
                <div
                  className={`w-2 h-2 rounded-full ${isRepositoryIndexed
                    ? "bg-green-500 animate-pulse"
                    : "bg-gray-500"
                    }`}
                />
                <p className="text-white text-sm">
                  {isAnalyzing ? "Indexing…" : isRepositoryIndexed ? "Indexed" : "Not indexed"}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <ChatContent />
    </Suspense>
  );
}
