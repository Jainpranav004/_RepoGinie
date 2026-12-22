"use client";

import Link from "next/link";
import Image from "next/image";

import { Inter } from "next/font/google";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "600", "700"],
});


import {
  Github,
  X,
  Key,
  ChevronDown,
  Eye,
  EyeOff,
  CheckCircle,
} from "lucide-react";
import { useState } from "react";
import { useApiKey } from "@/context/ApiKeyContext";
import { toast } from "sonner";

const PROVIDERS = [
  { id: "groq", name: "Groq", models: ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"] },
  { id: "gemini", name: "Gemini", models: ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash", "gemini-2.5-pro"] },
  { id: "openai", name: "OpenAI", models: ["gpt-5.4-mini", "gpt-4o-mini", "gpt-4o"] },
];

export default function Navbar() {
  const { credentials, saveCredentials, clearCredentials, hasApiKey } = useApiKey();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState(PROVIDERS[0]);
  const [selectedModel, setSelectedModel] = useState(PROVIDERS[0].models[0]);
  const [embedProvider, setEmbedProvider] = useState("gemini");
  const [embedKey, setEmbedKey] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);

  const separate = selectedProvider.id !== embedProvider;
  const savedKey = (id: string) => {
    if (credentials?.provider === id) return credentials.apiKey;
    if (credentials?.embedProvider === id) return credentials.embedKey;
    return "";
  };

  const openSettings = () => {
    const active = PROVIDERS.find(p => p.id === credentials?.provider) ?? PROVIDERS[0];
    setSelectedProvider(active);
    setSelectedModel(credentials?.model ?? active.models[0]);
    setEmbedProvider(credentials?.embedProvider ?? "gemini");
    setIsModalOpen(true);
  };

  const handleProviderChange = (id: string) => {
    const provider = PROVIDERS.find(p => p.id === id);
    if (!provider || id === selectedProvider.id) return;
    setSelectedProvider(provider);
    setSelectedModel(provider.models[0]);
    setShowKey(false);
    setApiKey("");
    setEmbedKey("");
  };

  const handleClose = () => {
    setIsModalOpen(false);
    setApiKey("");
    setEmbedKey("");
    setShowKey(false);
  };

  const handleSaveApiKey = () => {
    const chat = apiKey.trim() || savedKey(selectedProvider.id);
    const embedding = separate ? embedKey.trim() || savedKey(embedProvider) : chat;
    if (!chat || !embedding) {
      toast.warning("Enter a key for each selected provider.");
      return;
    }
    if ((separate && chat === embedding) || embedding.startsWith("gsk_")) {
      toast.error("Use the embedding provider’s own key.");
      return;
    }
    saveCredentials({
      provider: selectedProvider.id, model: selectedModel, apiKey: chat,
      embedProvider, embedKey: embedding,
    });
    toast.success(`Chat model set to ${selectedModel}`);
    handleClose();
  };

  const handleClear = () => {
    clearCredentials();
    handleClose();
    toast.success("Keys cleared.");
  };

  return (
    <>
      <nav className="fixed top-0 w-full z-50 bg-white/80 backdrop-blur-xl border-b border-black-200 transition-all">
        <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
          {/* Logo */}
          <Link
            href="/"
            className="flex items-center gap-2 hover:opacity-80 transition-opacity"
          >
            <div className="w-12 h-12 relative rounded-3xl overflow-hidden shadow-sm">
              <Image
                src="/logo2.jpg"   // place inside /public/logo.png
                alt="RepoGinie Logo"
                fill
                sizes="50px"
                className="object-cover"
                priority
              />
            </div>

            <span
              className={`${inter.className} text-xl font-bold text-zinc-950 tracking-tight`}
            >
              RepoGinie
            </span>
          </Link>

          {/* Right Navigation */}
          <div className="flex items-center gap-8">
            <Link
              href="/"
              className="relative text-zinc-500 hover:text-zinc-950 transition-colors text-sm font-medium group"
            >
              Home
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-zinc-950 transition-all duration-300 group-hover:w-full rounded-full" />
            </Link>
            <Link
              href="/chat"
              className="relative text-zinc-500 hover:text-zinc-950 transition-colors text-sm font-medium group"
            >
              Chat
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-zinc-950 transition-all duration-300 group-hover:w-full rounded-full" />
            </Link>
            <a
              href="https://github.com/Jainpranav004"
              target="_blank"
              rel="noopener noreferrer"
              className="relative text-zinc-500 hover:text-zinc-950 transition-colors text-sm font-medium flex items-center gap-2 group"
            >
              <Github className="w-4 h-4" />
              <span>GitHub</span>
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-zinc-950 transition-all duration-300 group-hover:w-full rounded-full" />
            </a>
            <button
              onClick={openSettings}
              className="px-4 py-2 bg-white border border-zinc-200 hover:bg-zinc-50 text-zinc-900 rounded-lg text-sm font-medium transition-all shadow-sm flex items-center gap-2"
            >
              {hasApiKey ? (
                <CheckCircle className="w-4 h-4 text-green-500" />
              ) : (
                <Key className="w-4 h-4 text-zinc-500" />
              )}
              API Keys
            </button>
          </div>
        </div>
      </nav>

      {/* API Keys Modal */}
      {isModalOpen && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center p-4"
          onClick={handleClose}
        >
          {/* Backdrop */}
          <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" />

          {/* Modal */}
          <div
            className="relative w-full max-w-md max-h-[90dvh] overflow-y-auto bg-neutral-950 border border-neutral-800 rounded-2xl shadow-2xl shadow-black/60"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div className="flex items-center justify-between p-6 border-b border-neutral-800">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 bg-gradient-to-br from-blue-500/20 to-purple-600/20 rounded-lg flex items-center justify-center">
                  <Key className="w-5 h-5 text-blue-400" />
                </div>
                <div>
                  <h2 className="text-white font-semibold text-base">
                    API Keys
                  </h2>
                  <p className="text-neutral-400 text-xs mt-0.5">
                    {credentials ? "Active model · " + credentials.model : "Choose your provider"}
                  </p>
                </div>
              </div>
              <button
                onClick={handleClose}
                className="text-neutral-400 hover:text-white transition-colors p-1.5 rounded-lg hover:bg-neutral-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Body */}
            <div className="p-6 space-y-5">
              {credentials && (
                <button type="button" onClick={handleClear}
                  className="text-sm text-red-300 hover:underline">
                  Clear both keys
                </button>
              )}
              {/* Provider Selection */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">
                  Provider
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {PROVIDERS.map((provider) => (
                    <button
                      key={provider.id}
                      onClick={() => handleProviderChange(provider.id)}
                      className={`py-2.5 px-3 rounded-lg text-sm font-medium transition-all border ${selectedProvider.id === provider.id
                        ? "bg-gradient-to-r from-blue-500/20 to-purple-600/20 border-blue-500/50 text-white"
                        : "bg-neutral-900 border-neutral-800 text-neutral-400 hover:text-white hover:border-neutral-700"
                        }`}
                    >
                      {provider.name}
                    </button>
                  ))}
                </div>
              </div>

              {/* Model Selection */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">
                  Model
                </label>
                <div className="relative">
                  <select
                    value={selectedModel}
                    onChange={(e) => setSelectedModel(e.target.value)}
                    className="w-full appearance-none px-4 py-3 bg-neutral-900 border border-neutral-800 rounded-lg text-white text-sm focus:outline-none focus:border-blue-500 transition-colors cursor-pointer pr-10"
                  >
                    {selectedProvider.models.map((model) => (
                      <option
                        key={model}
                        value={model}
                        className="bg-neutral-900"
                      >
                        {model}{model.startsWith("qwen/") ? " (preview)" : ""}
                      </option>
                    ))}
                  </select>
                  <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-400 pointer-events-none" />
                </div>
              </div>

              {/* API Key Input */}
              <div className="space-y-2">
                <label className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">
                  {selectedProvider.name} chat key
                </label>
                <div className="relative">
                  <input
                    type={showKey ? "text" : "password"}
                    autoComplete="off"
                    spellCheck={false}
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder={savedKey(selectedProvider.id) ? "Leave blank to reuse saved key" : "Enter chat API key"}
                    className="w-full px-4 py-3 bg-neutral-900 border border-neutral-800 rounded-lg text-white placeholder-neutral-500 text-sm focus:outline-none focus:border-blue-500 transition-colors pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-neutral-400 hover:text-white transition-colors"
                  >
                    {showKey ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
              <div className="space-y-2">
                <label htmlFor="embedding-provider" className="text-xs font-semibold uppercase text-neutral-400">
                  Embeddings · match your Pinecone index
                </label>
                <select id="embedding-provider" value={embedProvider}
                  onChange={e => { setEmbedProvider(e.target.value); setEmbedKey(""); }}
                  className="w-full rounded-lg border border-neutral-700 bg-neutral-900 p-3 text-sm text-white">
                  <option value="gemini">Gemini (3072 dimensions)</option>
                  <option value="openai">OpenAI (1536 dimensions)</option>
                </select>
                {separate && (
                  <input type="password" autoComplete="off" spellCheck={false}
                    aria-label={embedProvider + " embedding API key"}
                    value={embedKey} onChange={e => setEmbedKey(e.target.value)}
                    placeholder={savedKey(embedProvider) ? "Using saved embedding key" : "Enter " + embedProvider + " embedding key"}
                    className="w-full rounded-lg border border-neutral-700 bg-neutral-900 p-3 text-sm text-white" />
                )}
                <p className="text-xs text-neutral-400">
                  Keys stay in memory until refresh and are sent to the backend.
                  The chat provider receives your question and retrieved code.
                  Embeddings have separate quotas. Changing embeddings requires analysis.
                </p>
              </div>
            </div>

            {/* Footer Actions */}
            <div className="flex gap-3 px-6 pb-6">
              <button
                onClick={handleClose}
                className="flex-1 py-2.5 bg-neutral-900 hover:bg-neutral-800 border border-neutral-800 hover:border-neutral-700 text-neutral-300 hover:text-white rounded-lg text-sm font-medium transition-all"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveApiKey}
                className="flex-1 py-2.5 bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white rounded-lg text-sm font-medium transition-all hover:shadow-lg hover:shadow-blue-500/20 disabled:opacity-40 disabled:cursor-not-allowed"
                
              >
                Apply settings
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
