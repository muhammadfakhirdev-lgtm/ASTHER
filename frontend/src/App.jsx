import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, BarChart3, Globe, ShieldCheck, Zap, Mic } from 'lucide-react';
import { motion } from 'framer-motion';

function App() {
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: `**SYSTEM ONLINE.**
      
I am **ASTHER**, your Autonomous Enterprise Agent.

**Active Modules:**
🐙 GitHub (issues & repos)
📂 Local Filesystem (read/write)
☁️ Google Drive (upload/manage)
💬 Slack (read channels)
📈 Financial Intel (Yahoo Finance)
📝 Notion (create pages)

Awaiting your command.` 
    }
  ]);
  
  const messagesEndRef = useRef(null);
  const scrollToBottom = () => messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  useEffect(scrollToBottom, [messages]);

  // VOICE MODE (MAZEED FEATURE)
  const startListening = () => {
    if ('webkitSpeechRecognition' in window) {
      const recognition = new window.webkitSpeechRecognition();
      recognition.continuous = false;
      recognition.lang = 'en-US';
      
      recognition.onstart = () => setIsListening(true);
      recognition.onend = () => setIsListening(false);
      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        setQuery(transcript);
      };
      
      recognition.start();
    } else {
      alert("Voice input requires Google Chrome.");
    }
  };

  const handleSend = async () => {
    if (!query.trim()) return;

    const userMsg = { role: 'user', content: query };
    setMessages(prev => [...prev, userMsg]);
    setQuery('');
    setIsLoading(true);

    try {
      const res = await fetch('http://127.0.0.1:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: userMsg.content }),
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', content: "Error: Connection to Neural Core failed." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-[#09090b] text-gray-100 overflow-hidden">
      
      {/* SIDEBAR */}
      <div className="w-64 border-r border-[#27272a] bg-[#0c0c0e] hidden md:flex flex-col p-4">
        <div className="flex items-center gap-2 mb-8 px-2">
          <div className="w-8 h-8 bg-indigo-500 rounded-lg flex items-center justify-center shadow-[0_0_15px_rgba(99,102,241,0.5)]">
            <Zap size={20} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-wider">ASTHER</h1>
        </div>

        <div className="space-y-6">
          <div>
            <p className="text-xs font-bold text-gray-500 uppercase tracking-widest mb-3 px-2">Active Modules</p>
            <div className="space-y-2">
              <StatusItem icon={<Globe size={16} />} label="Google Drive" status="Connected" />
              <StatusItem icon={<ShieldCheck size={16} />} label="GitHub Secure" status="Connected" />
              <StatusItem icon={<BarChart3 size={16} />} label="Slack Analytics" status="Connected" />
            </div>
          </div>
        </div>
        
        <div className="mt-auto pt-4 border-t border-[#27272a]">
           <p className="text-xs text-gray-500">System Status: <span className="text-green-500">Operational</span></p>
        </div>
      </div>

      {/* MAIN CHAT AREA */}
      <div className="flex-1 flex flex-col relative bg-[url('https://grainy-gradients.vercel.app/noise.svg')]">
        
        <header className="h-16 border-b border-[#27272a] flex items-center justify-between px-6 bg-[#09090b]/80 backdrop-blur">
          <h2 className="text-sm font-medium text-gray-400">Executive Automation Suite</h2>
          <div className="text-xs px-2 py-1 bg-indigo-500/10 text-indigo-400 rounded border border-indigo-500/20">BETA ACCESS</div>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth">
          {messages.map((msg, idx) => (
            <motion.div 
              key={idx}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
            >
              <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${msg.role === 'assistant' ? 'bg-indigo-600' : 'bg-gray-700'}`}>
                {msg.role === 'assistant' ? <Bot size={18} /> : <User size={18} />}
              </div>
              
              <div className={`p-4 rounded-2xl max-w-[80%] leading-relaxed whitespace-pre-wrap ${
                msg.role === 'assistant' 
                  ? 'bg-[#18181b] border border-[#27272a] shadow-sm' 
                  : 'bg-indigo-600 text-white shadow-[0_4px_14px_rgba(99,102,241,0.4)]'
              }`}>
                 {msg.content}
              </div>
            </motion.div>
          ))}
          
          {isLoading && (
            <div className="flex gap-4">
              <div className="w-8 h-8 bg-indigo-600 rounded-full flex items-center justify-center animate-pulse"><Bot size={18}/></div>
              <div className="p-4 bg-[#18181b] border border-[#27272a] rounded-2xl text-gray-400 text-sm">Analyzing request...</div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* INPUT AREA WITH VOICE */}
        <div className="p-4 border-t border-[#27272a] bg-[#09090b]">
          <div className="max-w-4xl mx-auto flex gap-3">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Command Asther to analyze, summarize, or execute..."
              className="flex-1 bg-[#18181b] border border-[#27272a] rounded-xl px-4 py-3 text-gray-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 placeholder-gray-600"
            />
            
            {/* MIC BUTTON */}
            <button 
              onClick={startListening}
              className={`p-3 rounded-xl transition-all ${isListening ? 'bg-red-500 animate-pulse text-white' : 'bg-[#27272a] text-gray-400 hover:bg-[#3f3f46]'}`}
            >
              <Mic size={20} />
            </button>

            <button 
              onClick={handleSend}
              disabled={isLoading}
              className="bg-indigo-600 hover:bg-indigo-500 text-white p-3 rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Send size={20} />
            </button>
          </div>
          <p className="text-center text-[10px] text-gray-600 mt-2">Asther Enterprise System © 2026. Authorized Personnel Only.</p>
        </div>
      </div>
    </div>
  );
}

const StatusItem = ({ icon, label, status }) => (
  <div className="flex items-center justify-between p-2 rounded hover:bg-white/5 transition-colors cursor-pointer group">
    <div className="flex items-center gap-3 text-gray-400 group-hover:text-gray-200">
      {icon}
      <span className="text-sm font-medium">{label}</span>
    </div>
    <div className="w-1.5 h-1.5 rounded-full bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]" />
  </div>
);

export default App;