import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Globe, Link as LinkIcon, AlertCircle, CheckCircle, Loader2, Trash2, ChevronDown, ChevronUp } from 'lucide-react';

export default function UploadArea({ urls = [], onIngest, onDelete, status }) {
    const [inputUrl, setInputUrl] = useState('');
    const [maxDepth, setMaxDepth] = useState(1);
    const [maxPages, setMaxPages] = useState(20);
    const [showAdvanced, setShowAdvanced] = useState(false);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!inputUrl.trim()) return;
        
        let targetUrl = inputUrl.trim();
        // Prepend https:// if protocol is missing
        if (!/^https?:\/\//i.test(targetUrl)) {
            targetUrl = 'https://' + targetUrl;
        }
        
        onIngest(targetUrl, maxDepth, maxPages);
        setInputUrl('');
    };

    return (
        <div className="flex flex-col gap-5 h-full">
            {/* Link Ingestion Form */}
            <form onSubmit={handleSubmit} className="flex flex-col gap-3">
                <div className="flex flex-col gap-1.5">
                    <label className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Scrape Web Link
                    </label>
                    <div className="relative flex items-center">
                        <div className="absolute left-3.5 text-slate-500">
                            <Globe size={18} />
                        </div>
                        <input
                            type="text"
                            placeholder="https://docs.python.org/3/"
                            value={inputUrl}
                            onChange={(e) => setInputUrl(e.target.value)}
                            className="w-full pl-10 pr-24 py-3 bg-slate-900/90 border border-slate-700/80 rounded-xl text-sm focus:outline-none focus:border-blue-500 text-white placeholder-slate-600 transition-colors shadow-inner"
                        />
                        <button
                            type="submit"
                            disabled={status === 'uploading'}
                            className="absolute right-2 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:bg-blue-800 disabled:text-slate-400 rounded-lg text-xs font-semibold text-white transition-colors flex items-center gap-1 shadow-md"
                        >
                            {status === 'uploading' ? (
                                <Loader2 size={13} className="animate-spin" />
                            ) : (
                                <LinkIcon size={13} />
                            )}
                            Crawl
                        </button>
                    </div>
                </div>

                {/* Advanced Crawl Options */}
                <div className="border border-slate-800/80 rounded-xl overflow-hidden bg-slate-900/30">
                    <button
                        type="button"
                        onClick={() => setShowAdvanced(!showAdvanced)}
                        className="w-full px-4 py-2 flex items-center justify-between text-xs text-slate-400 hover:text-slate-300 font-semibold transition-colors"
                    >
                        <span>Crawl Settings</span>
                        {showAdvanced ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </button>
                    
                    <AnimatePresence>
                        {showAdvanced && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                className="px-4 pb-4 pt-1 flex flex-col gap-3 border-t border-slate-800/40 text-xs"
                            >
                                <div className="flex justify-between items-center gap-4">
                                    <span className="text-slate-400 font-medium">Crawl Depth:</span>
                                    <div className="flex gap-1.5 bg-slate-900 p-0.5 rounded-lg border border-slate-800">
                                        {[0, 1, 2].map((depth) => (
                                            <button
                                                key={depth}
                                                type="button"
                                                onClick={() => setMaxDepth(depth)}
                                                className={`px-2.5 py-1 rounded-md font-bold transition-all ${
                                                    maxDepth === depth
                                                        ? 'bg-blue-600 text-white'
                                                        : 'text-slate-500 hover:text-slate-300'
                                                }`}
                                            >
                                                {depth === 0 ? 'Single Page' : `Depth ${depth}`}
                                            </button>
                                        ))}
                                    </div>
                                </div>
                                <div className="flex justify-between items-center gap-4">
                                    <span className="text-slate-400 font-medium">Max Crawled Pages:</span>
                                    <select
                                        value={maxPages}
                                        onChange={(e) => setMaxPages(Number(e.target.value))}
                                        className="bg-slate-900 border border-slate-800 rounded-lg p-1.5 text-slate-300 font-semibold focus:outline-none"
                                    >
                                        <option value={5}>5 pages</option>
                                        <option value={10}>10 pages</option>
                                        <option value={20}>20 pages</option>
                                        <option value={50}>50 pages</option>
                                    </select>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>
                </div>
            </form>

            {/* Status Notifications */}
            <AnimatePresence mode="wait">
                {status === 'uploading' && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        className="p-3.5 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center gap-3"
                    >
                        <Loader2 size={18} className="text-blue-400 animate-spin" />
                        <span className="text-xs font-semibold text-blue-200">Crawling & indexing links...</span>
                    </motion.div>
                )}
                {status === 'success' && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        className="p-3.5 rounded-xl bg-green-500/10 border border-green-500/20 flex items-center gap-3"
                    >
                        <CheckCircle size={18} className="text-green-400" />
                        <span className="text-xs font-semibold text-green-200">Crawling complete!</span>
                    </motion.div>
                )}
                {status === 'error' && (
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0 }}
                        className="p-3.5 rounded-xl bg-red-500/10 border border-red-500/20 flex items-center gap-3"
                    >
                        <AlertCircle size={18} className="text-red-400" />
                        <span className="text-xs font-semibold text-red-200">Crawling failed.</span>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* Crawled URL List */}
            <div className="flex-1 overflow-hidden flex flex-col mt-2">
                <div className="flex items-center justify-between mb-3 px-1">
                    <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                        Crawled Links ({urls.length})
                    </h3>
                </div>

                <div className="flex-1 overflow-y-auto pr-1 space-y-2 scrollbar-thin">
                    {urls.length === 0 ? (
                        <div className="text-center py-10 opacity-30 border-2 border-dashed border-slate-800 rounded-2xl flex flex-col items-center justify-center">
                            <Globe size={40} className="mx-auto mb-2 text-slate-600" />
                            <p className="text-xs font-medium">No links crawled yet</p>
                        </div>
                    ) : (
                        urls.map((url, i) => {
                            const domain = new URL(url).hostname;
                            const path = url.replace(`https://${domain}`, '').replace(`http://${domain}`, '');
                            return (
                                <motion.div
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: i * 0.03 }}
                                    key={url}
                                    className="flex items-center gap-3 p-3 rounded-xl bg-slate-900/40 border border-slate-800/80 hover:bg-slate-800/40 hover:border-slate-700/60 transition-all group"
                                >
                                    <div className="p-2 bg-slate-900/80 rounded-lg text-slate-400 group-hover:text-blue-400 transition-colors shrink-0">
                                        <Globe size={14} />
                                    </div>
                                    <div className="flex flex-col min-w-0 flex-1">
                                        <span className="text-xs text-slate-300 font-semibold truncate" title={url}>
                                            {path || '/'}
                                        </span>
                                        <span className="text-[10px] text-slate-500 truncate">
                                            {domain}
                                        </span>
                                    </div>
                                    <button
                                        onClick={(e) => onDelete(url, e)}
                                        className="p-1.5 rounded-md text-slate-400 hover:text-red-400 hover:bg-red-500/10 transition-all shrink-0"
                                        title="Delete URL"
                                    >
                                        <Trash2 size={13} />
                                    </button>
                                </motion.div>
                            );
                        })
                    )}
                </div>
            </div>
        </div>
    );
}
