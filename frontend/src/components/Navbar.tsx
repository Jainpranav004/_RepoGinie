// frontend/src/components/Navbar.tsx

"use client";

import Link from "next/link";
import Image from "next/image";
import { Inter } from "next/font/google";
import { useState } from "react";
import { toast } from "sonner";
import { useApiKey } from "@/context/ApiKeyContext";

import {
  Github,
  X,
  Key,
  ChevronDown,
  Eye,
  EyeOff,
  CheckCircle,
  Trash2,
  ShieldCheck,
} from "lucide-react";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "600", "700"],
});

interface Provider {
  id: string;
  name: string;
  models: string[];
}

const PROVIDERS: Provider[] = [
  {
    id: "openai",
    name: "OpenAI",
    models: ["gpt-4o", "gpt-4o-mini"],
  },
  {
    id: "gemini",
    name: "Gemini",
    models: [
      "models/gemini-2.5-flash",
      "models/gemini-2.5-pro",
    ],
  },
  // Anthropic will be restored after separating embedding providers.
];

export default function Navbar() {
  const {
    credentials,
    saveCredentials,
    clearCredentials,
    hasApiKey,
  } = useApiKey();

  const [isModalOpen, setIsModalOpen] = useState(false);

  const [selectedProvider, setSelectedProvider] =
    useState<Provider>(PROVIDERS[0]);

  const [selectedModel, setSelectedModel] = useState(
    PROVIDERS[0].models[0],
  );

  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);

  // Open API key configuration modal
  const handleOpen = () => {
    const activeProvider =
      PROVIDERS.find(
        (provider) => provider.id === credentials?.provider,
      ) ?? PROVIDERS[0];

    setSelectedProvider(activeProvider);

    setSelectedModel(
      credentials?.model ?? activeProvider.models[0],
    );

    setApiKey("");
    setShowKey(false);
    setIsModalOpen(true);
  };

  // Handle provider selection
  const handleProviderChange = (providerId: string) => {
    const provider = PROVIDERS.find(
      (item) => item.id === providerId,
    );

    if (!provider) return;

    setSelectedProvider(provider);
    setSelectedModel(provider.models[0]);
    setApiKey("");
    setShowKey(false);
  };

  // Close modal and clear temporary input
  const handleClose = () => {
    setIsModalOpen(false);
    setApiKey("");
    setShowKey(false);
  };

  // Save credentials in React Context
  const handleSaveApiKey = () => {
    if (!apiKey.trim()) {
      toast.warning("Please enter an API key");
      return;
    }

    if (!selectedProvider || !selectedModel) {
      toast.warning("Please select a provider and model");
      return;
    }

    try {
      saveCredentials({
        provider: selectedProvider.id,
        model: selectedModel,
        apiKey: apiKey.trim(),
      });

      toast.success(
        `${selectedProvider.name} API key configured successfully!`,
        {
          description: `Model: ${selectedModel}`,
        },
      );

      handleClose();
    } catch {
      toast.error("Unable to configure API key");
    }
  };

  // Clear active credentials
  const handleClearApiKey = () => {
    clearCredentials();

    setSelectedProvider(PROVIDERS[0]);
    setSelectedModel(PROVIDERS[0].models[0]);

    handleClose();

    toast.success("API key cleared successfully");
  };

  return (
    <>
      {/* Navigation Bar */}
      <nav className="fixed top-0 w-full z-50 bg-white/80 backdrop-blur-xl border-b border-zinc-200 transition-all">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
          {/* Logo */}
          <Link
            href="/"
            className="flex items-center gap-2 hover:opacity-80 transition-opacity"
          >
            <div className="w-12 h-12 relative rounded-3xl overflow-hidden shadow-sm">
              <Image
                src="/logo2.jpg"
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
          <div className="flex items-center gap-3 sm:gap-8">
            <Link
              href="/"
              className="hidden sm:block relative text-zinc-500 hover:text-zinc-950 transition-colors text-sm font-medium group"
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
              href="https://github.com/Jainpranav004/_RepoGinie"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden md:flex relative text-zinc-500 hover:text-zinc-950 transition-colors text-sm font-medium items-center gap-2 group"
            >
              <Github className="w-4 h-4" />

              <span>GitHub</span>

              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-zinc-950 transition-all duration-300 group-hover:w-full rounded-full" />
            </a>

            {/* API Key Button */}
            <button
              type="button"
              onClick={handleOpen}
              className="px-3 sm:px-4 py-2 bg-white border border-zinc-200 hover:bg-zinc-50 text-zinc-900 rounded-lg text-sm font-medium transition-all shadow-sm flex items-center gap-2 cursor-pointer"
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

      {/* API Key Configuration Modal */}
      {isModalOpen && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
          onClick={handleClose}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="api-key-modal-title"
            className="relative w-full max-w-md max-h-[90vh] overflow-y-auto bg-neutral-950 border border-neutral-800 rounded-2xl shadow-2xl shadow-black/60"
            onClick={(event) => event.stopPropagation()}
            onKeyDown={(event) => {
              if (event.key === "Escape") {
                handleClose();
              }
            }}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between p-6 border-b border-neutral-800">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 bg-gradient-to-br from-blue-500/20 to-purple-600/20 rounded-lg flex items-center justify-center">
                  <Key className="w-5 h-5 text-blue-400" />
                </div>

                <div>
                  <h2
                    id="api-key-modal-title"
                    className="text-white font-semibold text-base"
                  >
                    API Configuration
                  </h2>

                  <p className="text-neutral-400 text-xs mt-0.5">
                    Configure your AI provider credentials
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={handleClose}
                aria-label="Close API configuration"
                className="text-neutral-400 hover:text-white transition-colors p-1.5 rounded-lg hover:bg-neutral-800 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 space-y-5">
              {/* Active Credential Status */}
              {hasApiKey && credentials && (
                <div className="flex items-center justify-between gap-3 p-3 rounded-xl bg-green-500/10 border border-green-500/20">
                  <div className="flex items-center gap-3 min-w-0">
                    <CheckCircle className="w-5 h-5 text-green-400 shrink-0" />

                    <div className="min-w-0">
                      <p className="text-sm text-green-400 font-medium">
                        API Key Configured
                      </p>

                      <p className="text-xs text-neutral-400 mt-1 truncate">
                        {credentials.provider} •{" "}
                        {credentials.model.replace("models/", "")}
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleClearApiKey}
                    aria-label="Clear API key"
                    title="Clear API key"
                    className="flex items-center gap-1.5 text-red-400 hover:text-red-300 hover:bg-red-500/10 rounded-lg p-2 transition-colors cursor-pointer"
                  >
                    <Trash2 className="w-4 h-4" />

                    <span className="text-xs">Clear</span>
                  </button>
                </div>
              )}

              {/* Provider Selection */}
              <div className="space-y-2">
                <p className="text-xs font-semibold text-neutral-400 uppercase tracking-wider">
                  Provider
                </p>

                <div className="grid grid-cols-2 gap-2">
                  {PROVIDERS.map((provider) => (
                    <button
                      key={provider.id}
                      type="button"
                      aria-pressed={
                        selectedProvider.id === provider.id
                      }
                      onClick={() =>
                        handleProviderChange(provider.id)
                      }
                      className={`py-3 px-4 rounded-lg text-sm font-medium border transition-all cursor-pointer ${
                        selectedProvider.id === provider.id
                          ? "bg-blue-500/10 border-blue-500 text-blue-400"
                          : "bg-neutral-900 border-neutral-800 text-neutral-400 hover:border-neutral-600 hover:text-white"
                      }`}
                    >
                      {provider.name}
                    </button>
                  ))}
                </div>
              </div>

              {/* Model Selection */}
              <div className="space-y-2">
                <label
                  htmlFor="model-selection"
                  className="text-xs font-semibold text-neutral-400 uppercase tracking-wider"
                >
                  Model
                </label>

                <div className="relative">
                  <select
                    id="model-selection"
                    value={selectedModel}
                    onChange={(event) =>
                      setSelectedModel(event.target.value)
                    }
                    className="w-full appearance-none px-4 py-3 bg-neutral-900 border border-neutral-800 rounded-lg text-white text-sm focus:outline-none focus:border-blue-500 transition-colors cursor-pointer pr-10"
                  >
                    {selectedProvider.models.map((model) => (
                      <option
                        key={model}
                        value={model}
                        className="bg-neutral-900"
                      >
                        {model.replace("models/", "")}
                      </option>
                    ))}
                  </select>

                  <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-400 pointer-events-none" />
                </div>
              </div>

              {/* API Key Input */}
              <div className="space-y-2">
                <label
                  htmlFor="api-key-input"
                  className="text-xs font-semibold text-neutral-400 uppercase tracking-wider"
                >
                  API Key
                </label>

                <div className="relative">
                  <input
                    id="api-key-input"
                    type={showKey ? "text" : "password"}
                    value={apiKey}
                    onChange={(event) =>
                      setApiKey(event.target.value)
                    }
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        handleSaveApiKey();
                      }
                    }}
                    placeholder={`Enter your ${selectedProvider.name} API key...`}
                    autoComplete="off"
                    autoCorrect="off"
                    autoCapitalize="off"
                    spellCheck={false}
                    className="w-full px-4 py-3 pr-12 bg-neutral-900 border border-neutral-800 rounded-lg text-white text-sm placeholder:text-neutral-600 focus:outline-none focus:border-blue-500 transition-colors"
                  />

                  <button
                    type="button"
                    onClick={() =>
                      setShowKey((previous) => !previous)
                    }
                    aria-label={
                      showKey ? "Hide API key" : "Show API key"
                    }
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-neutral-400 hover:text-white transition-colors cursor-pointer"
                  >
                    {showKey ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Credential Privacy Information */}
              <div className="flex items-start gap-2.5 p-3 rounded-xl bg-blue-500/5 border border-blue-500/10">
                <ShieldCheck className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />

                <p className="text-xs text-neutral-400 leading-relaxed">
                  Your API key is kept in browser memory and cleared
                  when you refresh the page. It is sent to the
                  RepoGinie backend to process your AI requests.
                </p>
              </div>
            </div>

            {/* Footer Actions */}
            <div className="flex gap-3 px-6 pb-6">
              <button
                type="button"
                onClick={handleClose}
                className="flex-1 py-2.5 bg-neutral-900 hover:bg-neutral-800 border border-neutral-800 hover:border-neutral-700 text-neutral-300 hover:text-white rounded-lg text-sm font-medium transition-all cursor-pointer"
              >
                Cancel
              </button>

              <button
                type="button"
                onClick={handleSaveApiKey}
                disabled={!apiKey.trim()}
                className="flex-1 py-2.5 bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white rounded-lg text-sm font-medium transition-all shadow-sm hover:shadow-lg hover:shadow-blue-500/20 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
              >
                {hasApiKey ? "Update API Key" : "Save API Key"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}