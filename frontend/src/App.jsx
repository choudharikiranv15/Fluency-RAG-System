import { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import {
  MessageSquarePlus,
  Globe,
  Menu,
  X,
  Bot,
  Loader2,
  Send,
  Trash2,
  Sparkles,
  ChevronRight,
  Brain,
  Database,
  Copy,
  Check
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import UploadArea from './components/UploadArea';

// API Base URL
const API_URL = 'http://127.0.0.1:8000';

export default function App() {
  // State
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [files, setFiles] = useState([]); // This will store the ingested URLs
  
  // Load messages from localStorage or use default
  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem('chatHistory');
      if (saved) {
        return JSON.parse(saved);
      }
    } catch (err) {
      console.error('Failed to load chat history:', err);
    }
    return [{
      role: 'assistant',
      content: "# Welcome to Fluency RAG\n\nI'm ready to help! Enter website/documentation links on the left to crawl them, and I'll answer questions based **strictly** on their content.\n\nType a question below to get started."
    }];
  });
  
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [uploadStatus, setUploadStatus] = useState('idle');
  const [filesLoading, setFilesLoading] = useState(true);
  const [filterDomain, setFilterDomain] = useState('');

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isThinking]);

  // Save messages to localStorage whenever they change
  useEffect(() => {
    try {
      localStorage.setItem('chatHistory', JSON.stringify(messages));
    } catch (err) {
      console.error('Failed to save chat history:', err);
    }
  }, [messages]);

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    setFilesLoading(true);
    try {
      const res = await axios.get(`${API_URL}/documents`);
      setFiles(res.data.documents || []);
    } catch (err) {
      console.error("Failed to fetch documents", err);
    } finally {
      setFilesLoading(false);
    }
  };

  const handleDeleteUrl = async (url, e) => {
    e.stopPropagation();

    setFilesLoading(true);
    try {
      await axios.delete(`${API_URL}/documents`, { params: { url } });
      setFiles(prev => prev.filter(u => u !== url));
    } catch (err) {
      console.error("Failed to delete link", err);
      alert("Failed to delete link");
    } finally {
      setFilesLoading(false);
    }
  };

  const handleClearDatabase = async () => {
    setFilesLoading(true);
    try {
      await axios.delete(`${API_URL}/clear`);
      setFiles([]);
      alert("✅ Knowledge base cleared successfully.");
    } catch (err) {
      console.error("Failed to clear database", err);
      alert("Failed to clear database");
    } finally {
      setFilesLoading(false);
    }
  };

  const handleIngestUrls = async (url, depth, pages) => {
    setUploadStatus('uploading');
    try {
      await axios.post(`${API_URL}/ingest-urls`, {
        urls: [url],
        max_depth: depth,
        max_pages: pages
      });
      await fetchDocuments(); // Refresh URLs list
      setUploadStatus('success');
      setTimeout(() => {
        setUploadStatus('idle');
      }, 2000);
    } catch (error) {
      console.error(error);
      setUploadStatus('error');
      
      let errorMsg = 'Failed to crawl website. ';
      if (error.response) {
        const status = error.response.status;
        const detail = error.response.data?.detail || '';
        
        if (status === 409) {
          errorMsg = `📁 Duplicate URL: ${detail}`;
        } else if (status === 429) {
          errorMsg = '⏱️ Too many requests. Please wait a minute and try again.';
        } else {
          errorMsg += detail || 'Unknown error';
        }
      } else if (error.request) {
        errorMsg = '🔌 Cannot reach the API server. Check if backend is running.';
      }
      alert(errorMsg);
      setTimeout(() => setUploadStatus('idle'), 2000);
    }
  };

  // Chat Logic
  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || isThinking) return;

    const question = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: question }]);
    setIsThinking(true);
    
    // Create history for backend (skip the first welcome message if it's there)
    const history = messages
      .filter((msg, i) => i !== 0 || msg.role !== 'assistant' || !msg.content.includes('# Welcome'))
      .map(msg => ({ role: msg.role, content: msg.content }));

    try {
      // Add empty assistant message that we will stream into
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: '',
        sources: [],
        context: ''
      }]);

      const response = await fetch(`${API_URL}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: question,
          history: history,
          filter_domain: filterDomain || null,
          provider: 'auto'
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      
      let done = false;
      let currentContent = '';
      let currentSources = [];

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n\n');
          
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                
                if (data.type === 'answer') {
                  currentContent += data.content;
                  setMessages(prev => {
                    const newMsgs = [...prev];
                    newMsgs[newMsgs.length - 1].content = currentContent;
                    return newMsgs;
                  });
                } else if (data.type === 'sources') {
                  currentSources = data.sources;
                  setMessages(prev => {
                    const newMsgs = [...prev];
                    newMsgs[newMsgs.length - 1].sources = currentSources;
                    return newMsgs;
                  });
                } else if (data.type === 'error') {
                   throw new Error(data.message);
                }
              } catch (e) {
                // Ignore parse errors on incomplete chunks
              }
            }
          }
        }
      }
    } catch (error) {
      console.error(error);
      setMessages(prev => {
        const newMsgs = [...prev];
        newMsgs[newMsgs.length - 1].content = `**Error**: ${error.message || 'Something went wrong.'}`;
        return newMsgs;
      });
    } finally {
      setIsThinking(false);
    }
  };

  return (
    <div className="flex h-screen bg-[#212121] text-[#ECECEC] font-sans overflow-hidden">

      {/* SIDEBAR */}
      <div className={`${sidebarOpen ? 'w-[320px] translate-x-0' : 'w-0 -translate-x-full ml-0'} bg-[#171717] transition-all duration-300 ease-in-out flex flex-col border-r border-[#333] fixed md:relative z-20 h-full`}>

        {/* Sidebar Header */}
        <div className="p-4 flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold text-lg tracking-tight">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white">
              <Globe size={18} />
            </div>
            Fluency RAG
          </div>
          <button onClick={() => setSidebarOpen(false)} className="md:hidden p-1 hover:bg-[#333] rounded">
            <X size={20} />
          </button>
        </div>

        <div className="p-4 flex-1 overflow-y-auto flex flex-col">
          {/* New Chat Button */}
          <button
            onClick={() => {
              setMessages([{
                role: 'assistant',
                content: "# Welcome to Fluency RAG\n\nI'm ready to help! Enter website/documentation links on the left to crawl them, and I'll answer questions based **strictly** on their content.\n\nType a question below to get started."
              }]);
              localStorage.removeItem('chatHistory');
            }}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl bg-[#2F2F2F] hover:bg-[#424242] transition-all mb-4 text-sm font-medium group shrink-0"
          >
            <MessageSquarePlus size={18} className="text-blue-400 group-hover:text-blue-300" />
            New Conversation
          </button>

          {/* Divider */}
          <div className="h-px bg-[#333] mb-4 mx-2 shrink-0"></div>

          {/* URL Scraper and list component */}
          <div className="flex-1 min-h-0">
            <UploadArea
              urls={files}
              onIngest={handleIngestUrls}
              onDelete={handleDeleteUrl}
              status={uploadStatus}
            />
          </div>
          
          {/* Clear Knowledge Base Button */}
          {files.length > 0 && (
            <button
              onClick={handleClearDatabase}
              className="mt-4 w-full py-2 border border-red-500/20 text-red-400 bg-red-500/5 hover:bg-red-500/10 transition-colors rounded-xl text-xs font-semibold flex items-center justify-center gap-1.5"
            >
              <Trash2 size={13} />
              Clear Knowledge Base
            </button>
          )}
        </div>
      </div>

      {/* MAIN CHAT AREA */}
      <div className="flex-1 flex flex-col relative h-full bg-[#212121]">

        {/* Top Navigation */}
        <div className="h-16 flex items-center px-4 md:px-6 bg-[#212121]/80 backdrop-blur text-[#ECECEC] border-b border-[#333]/30">
          {!sidebarOpen && (
            <button onClick={() => setSidebarOpen(true)} className="p-2 -ml-2 mr-2 hover:bg-[#333] rounded-lg transition-colors text-[#999] hover:text-white">
              <Menu size={20} />
            </button>
          )}
          <div className="flex-1 text-center md:text-left font-medium text-[#ECECEC] opacity-90">
            Fluency RAG <span className="text-[#666] text-sm ml-2 font-normal hidden md:inline">Link-based Knowledge Engine</span>
          </div>
        </div>

        {/* Chat History */}
        <div className="flex-1 overflow-y-auto w-full scrollbar-thin scrollbar-thumb-[#444] scrollbar-track-transparent">
          <div className="max-w-3xl mx-auto px-4 pb-12 pt-4 flex flex-col gap-6">
            {messages.map((msg, idx) => (
              <div key={idx} className="group w-full text-base">
                <div className="flex gap-4 md:gap-6">
                  {/* Avatar */}
                  <div className={`w-8 h-8 rounded-full shrink-0 flex items-center justify-center border ${msg.role === 'assistant'
                    ? 'bg-transparent border-[#444] text-green-400'
                    : 'bg-[#333] border-transparent text-[#EEE]'
                    }`}>
                    {msg.role === 'assistant' ? <Bot size={18} /> : <div className="text-xs font-bold">You</div>}
                  </div>

                  {/* Content */}
                  <div className="flex-1 overflow-hidden">
                    <div className="font-semibold text-sm mb-1 opacity-90">
                      {msg.role === 'assistant' ? 'AI Assistant' : 'You'}
                    </div>

                    {/* Reasoning Details */}
                    {msg.context && (
                      <details className="mb-4 group bg-blue-500/5 border border-blue-500/10 rounded-lg open:bg-blue-500/10 transition-all">
                        <summary className="cursor-pointer p-2.5 text-xs font-semibold text-blue-400 flex items-center gap-2 select-none hover:text-blue-300">
                          <Brain size={14} className="shrink-0" />
                          <span>Analyzed Context & Search Hits</span>
                          <ChevronRight size={12} className="ml-auto group-open:rotate-90 transition-transform opacity-50" />
                        </summary>
                        <div className="p-3 pt-0 text-xs text-blue-200/70 font-mono leading-relaxed max-h-60 overflow-y-auto scrollbar-thin scrollbar-thumb-blue-500/20 whitespace-pre-wrap">
                          {msg.context}
                        </div>
                      </details>
                    )}

                    <div className="prose prose-invert prose-p:leading-relaxed prose-pre:p-0 max-w-none text-[#ECECEC] prose-headings:font-semibold prose-a:text-blue-400 hover:prose-a:text-blue-300">
                      <ReactMarkdown
                        components={{
                          code({node, inline, className, children, ...props}) {
                            const match = /language-(\w+)/.exec(className || '')
                            return !inline && match ? (
                              <SyntaxHighlighter
                                {...props}
                                children={String(children).replace(/\n$/, '')}
                                style={vscDarkPlus}
                                language={match[1]}
                                PreTag="div"
                                className="rounded-md border border-[#444] text-sm my-4"
                              />
                            ) : (
                              <code {...props} className="bg-[#333] px-1.5 py-0.5 rounded text-sm text-pink-300">
                                {children}
                              </code>
                            )
                          }
                        }}
                      >
                        {msg.content}
                      </ReactMarkdown>

                      {/* References Card Grid */}
                      {msg.sources && msg.sources.length > 0 && (() => {
                        const uniqueUrls = Array.from(new Set(msg.sources));
                        
                        return (
                          <div className="mt-4 pt-2 border-t border-[#333]">
                            <details className="group/sources">
                              <summary className="flex items-center gap-2 cursor-pointer py-2 select-none text-[#888] hover:text-[#CCC] transition-colors">
                                <div className="flex items-center gap-1.5 text-[10px] uppercase font-bold tracking-wider">
                                  <Database size={12} className="text-blue-500" />
                                  <span>Verified References ({uniqueUrls.length})</span>
                                </div>
                                <ChevronRight size={12} className="ml-auto group-open/sources:rotate-90 transition-transform opacity-50" />
                              </summary>

                              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3 animate-in slide-in-from-top-2 duration-300 pb-2">
                                {uniqueUrls.map((url, i) => {
                                  let hostname = 'Web Link';
                                  let pathname = '/';
                                  try {
                                    const parsed = new URL(url);
                                    hostname = parsed.hostname;
                                    pathname = parsed.pathname;
                                  } catch (e) {
                                    hostname = url.replace('https://', '').replace('http://', '');
                                  }
                                  const displayLabel = pathname.length > 2 ? `${hostname}${pathname}` : hostname;

                                  return (
                                    <a
                                      key={i}
                                      href={url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="flex items-start gap-3 p-3 rounded-lg bg-[#252525] border border-[#333] hover:border-blue-500/50 hover:bg-[#2a2a2a] transition-all group/card cursor-pointer"
                                    >
                                      <div className="w-8 h-8 rounded bg-[#333] border border-[#444] flex items-center justify-center text-[#888] group-hover/card:text-blue-400 group-hover/card:border-blue-500/30 transition-colors shrink-0">
                                        <Globe size={16} />
                                      </div>
                                      <div className="flex-1 min-w-0 flex flex-col justify-center min-h-8">
                                        <div className="text-xs text-[#ECECEC] font-medium truncate" title={url}>
                                          {displayLabel}
                                        </div>
                                        <div className="text-[10px] text-blue-400 font-mono mt-0.5 flex items-center gap-1 truncate">
                                          <span className="w-1 h-1 rounded-full bg-blue-500 shrink-0"></span>
                                          <span className="truncate">Open Documentation Page</span>
                                        </div>
                                      </div>
                                    </a>
                                  );
                                })}
                              </div>
                            </details>
                          </div>
                        );
                      })()}
                    </div>
                  </div>
                </div>
              </div>
            ))}

            {isThinking && (
              <div className="flex gap-4 md:gap-6 animate-pulse">
                <div className="w-8 h-8 rounded-full border border-[#444] flex items-center justify-center text-green-500">
                  <Bot size={18} />
                </div>
                <div className="flex-1 space-y-2 py-1">
                  <div className="h-4 bg-[#333] rounded w-1/4"></div>
                  <div className="h-4 bg-[#333] rounded w-3/4 opacity-60"></div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} className="h-4" />
          </div>
        </div>

        {/* Input Area */}
        <div className="w-full flex-shrink-0 bg-gradient-to-t from-[#212121] via-[#212121] to-transparent pt-4 pb-8">
          <div className="max-w-3xl mx-auto px-4">
            
            {/* Filter Domain Dropdown */}
            {files.length > 0 && (
              <div className="mb-2 flex justify-end">
                <select 
                  className="bg-[#2F2F2F] text-xs text-[#ECECEC] border border-[#444] rounded px-2 py-1 outline-none"
                  value={filterDomain}
                  onChange={(e) => setFilterDomain(e.target.value)}
                >
                  <option value="">All Knowledge Base</option>
                  {Array.from(new Set(files.map(url => {
                    try { return new URL(url).hostname; } catch(e) { return url; }
                  }))).map((domain, i) => (
                    <option key={i} value={domain}>Only {domain}</option>
                  ))}
                </select>
              </div>
            )}
            
            <div className="relative group">
              <form onSubmit={handleSendMessage} className="relative flex items-end gap-2 bg-[#2F2F2F] border border-[#444] rounded-2xl px-4 py-3 shadow-lg focus-within:ring-1 focus-within:ring-white/20 hover:border-[#555] transition-all">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSendMessage(e);
                    }
                  }}
                  placeholder={files.length === 0 ? "Add documentation links first to start asking questions..." : "Ask anything about the crawled documentation..."}
                  className="w-full bg-transparent text-[#ECECEC] placeholder-[#777] resize-none outline-none max-h-[200px] min-h-[24px] py-1"
                  rows={1}
                  disabled={isThinking || files.length === 0}
                  style={{ height: 'auto', minHeight: '24px' }}
                  onInput={(e) => {
                    e.target.style.height = 'auto';
                    e.target.style.height = e.target.scrollHeight + 'px';
                  }}
                />
                <button
                  type="submit"
                  disabled={!input.trim() || isThinking || files.length === 0}
                  className="p-2 mb-0.5 rounded-lg bg-white text-black disabled:bg-[#444] disabled:text-[#888] transition-all hover:opacity-90 flex-shrink-0"
                >
                  {isThinking ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
                </button>
              </form>
              <div className="text-center text-xs mt-3 font-medium">
                {files.length === 0 ? (
                  <span className="text-yellow-500">⚠️ Please add and crawl web links first to start chatting</span>
                ) : (
                  <span className="text-[#666]">Answers are strictly sourced from your crawled links. Verify information using reference cards.</span>
                )}
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
