import { useState, useRef, useEffect } from 'react';
import { Sparkles, Cloud, CloudRain, Send, TrendingUp, FileText, DollarSign } from 'lucide-react';
import { LineChart, Line, ResponsiveContainer } from 'recharts';
import { generateAIResponse } from '@/services';

const weatherData = {
  current: 'Rain',
  temp: 18,
  forecast: [
    { day: 'Today', condition: 'Rain', temp: 18 },
    { day: 'Tomorrow', condition: 'Heavy Rain', temp: 16 },
    { day: 'Wed', condition: 'Cloudy', temp: 20 },
  ],
};

const demandSpike = [
  { hour: '6am', demand: 20 },
  { hour: '9am', demand: 45 },
  { hour: '12pm', demand: 120 },
  { hour: '3pm', demand: 180 },
  { hour: '6pm', demand: 220 },
  { hour: '9pm', demand: 95 },
];

interface ChatMessage {
  type: 'user' | 'ai';
  message: string;
  time: string;
  data?: any;
  loading?: boolean;
}

const chatHistory: ChatMessage[] = [
  {
    type: 'user',
    message: 'What should I restock today?',
    time: '10:24 AM',
  },
  {
    type: 'ai',
    message: 'Based on the storm forecast and current inventory levels, I recommend prioritizing:',
    time: '10:24 AM',
    data: {
      items: [
        { name: '1. Instant Noodles', reason: 'Stock at 35%, demand spike expected +200%' },
        { name: '2. Flashlights & Batteries', reason: 'Storm preparation, trending up' },
        { name: '3. Bottled Water', reason: 'Running low, weather-driven demand' },
        { name: '4. Canned Goods', reason: 'Emergency preparedness category' },
      ],
    },
  },
];

export function AICopilot() {
  const [message, setMessage] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>(chatHistory);

  /* Scroll ref */
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (text?: string) => {
    const inputMessage = text || message;
    if (!inputMessage.trim()) return;

    // Add User Message
    const userMsg: ChatMessage = {
      type: 'user',
      message: inputMessage,
      time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages(prev => [...prev, userMsg]);
    setMessage('');

    // Call AI Service
    try {
      // Temporary loading message
      setMessages(prev => [...prev, {
        type: 'ai',
        message: 'Thinking...',
        time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        loading: true
      }]);

      const response = await generateAIResponse(inputMessage);

      // Replace loading message with actual response
      setMessages(prev => {
        const filtered = prev.filter(m => !m.loading);
        return [...filtered, {
          type: 'ai',
          message: response.message,
          data: response.data,
          time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        }];
      });

    } catch (err) {
      setMessages(prev => {
        const filtered = prev.filter(m => !m.loading);
        return [...filtered, {
          type: 'ai',
          message: "Sorry, I'm having trouble connecting right now.",
          time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        }];
      });
    }
  };


  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">AI Copilot</h1>
      </div>

      {/* Main Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Weather Widget */}
          <div className="bg-gradient-to-br from-blue-500 to-blue-700 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)] text-white">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h2 className="text-2xl font-bold mb-1">Weather Impact</h2>
                <p className="text-blue-100 text-sm">Real-time demand predictions</p>
              </div>
              <CloudRain size={48} className="opacity-80" />
            </div>

            <div className="grid grid-cols-3 gap-4 mb-4">
              {weatherData.forecast.map((day, index) => (
                <div key={index} className="bg-white/10 backdrop-blur-sm rounded-lg p-3 text-center">
                  <div className="text-sm font-semibold mb-2">{day.day}</div>
                  <div className="text-2xl mb-1">{day.condition === 'Rain' || day.condition === 'Heavy Rain' ? '🌧️' : '☁️'}</div>
                  <div className="text-xs opacity-80">{day.temp}°C</div>
                </div>
              ))}
            </div>

            <div className="bg-white/20 backdrop-blur-sm rounded-lg p-4">
              <div className="flex items-start gap-3">
                <TrendingUp className="mt-1" size={20} />
                <div>
                  <div className="font-semibold mb-1">Heavy rain expected tomorrow</div>
                  <div className="text-sm text-blue-100">
                    Demand for Umbrellas <span className="font-bold">+200%</span>, Emergency Food <span className="font-bold">+150%</span>, Hot Beverages <span className="font-bold">+85%</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div
              onClick={() => handleSend("Generate a comprehensive inventory report")}
              className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 hover:shadow-md transition-shadow cursor-pointer"
            >
              <div className="bg-blue-100 dark:bg-blue-900/30 p-2 rounded-lg w-fit mb-3">
                <FileText className="text-[#4318FF] dark:text-[#6a4aff]" size={20} />
              </div>
              <h3 className="font-semibold text-gray-900 dark:text-white mb-1">Generate Report</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">Create detailed inventory analysis</p>
            </div>

            <div
              onClick={() => handleSend("Analyze pricing opportunities")}
              className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 hover:shadow-md transition-shadow cursor-pointer"
            >
              <div className="bg-green-100 dark:bg-green-900/30 p-2 rounded-lg w-fit mb-3">
                <DollarSign className="text-green-600 dark:text-green-400" size={20} />
              </div>
              <h3 className="font-semibold text-gray-900 dark:text-white mb-1">Optimize Pricing</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">Find revenue opportunities</p>
            </div>

            <div
              onClick={() => handleSend("Forecast demand for next month")}
              className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 hover:shadow-md transition-shadow cursor-pointer"
            >
              <div className="bg-purple-100 dark:bg-purple-900/30 p-2 rounded-lg w-fit mb-3">
                <TrendingUp className="text-purple-600 dark:text-purple-400" size={20} />
              </div>
              <h3 className="font-semibold text-gray-900 dark:text-white mb-1">Forecast Demand</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">Predict future stock needs</p>
            </div>
          </div>

          {/* Insights */}
          <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-[0px_4px_20px_rgba(0,0,0,0.05)]">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">Today's AI Insights</h2>
            <div className="space-y-3">
              <div className="p-4 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-200 dark:border-green-800">
                <div className="flex items-start gap-3">
                  <div className="text-2xl">✅</div>
                  <div>
                    <div className="font-semibold text-gray-900 dark:text-white">Revenue Opportunity</div>
                    <div className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                      Implementing dynamic pricing could increase revenue by $12K this week
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-orange-50 dark:bg-orange-900/20 rounded-lg border border-orange-200 dark:border-orange-800">
                <div className="flex items-start gap-3">
                  <div className="text-2xl">⚠️</div>
                  <div>
                    <div className="font-semibold text-gray-900 dark:text-white">Stock Alert</div>
                    <div className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                      15 SKUs will run out before next delivery if current sales pace continues
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
                <div className="flex items-start gap-3">
                  <div className="text-2xl">💡</div>
                  <div>
                    <div className="font-semibold text-gray-900 dark:text-white">Marketing Tip</div>
                    <div className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                      Bundle "Weekend Essentials" pack has 2.5x higher purchase rate when promoted on Friday
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right: Chat Panel */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-[0px_4px_20px_rgba(0,0,0,0.05)] flex flex-col h-[calc(100vh-12rem)] sticky top-24">
          {/* Chat Header */}
          <div className="p-6 border-b dark:border-gray-700">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
                <Sparkles className="text-white" size={24} />
              </div>
              <div>
                <h3 className="font-bold text-gray-900 dark:text-white">SmartGrocy AI</h3>
                <div className="text-xs text-green-600 flex items-center gap-1">
                  <span className="w-2 h-2 bg-green-600 rounded-full"></span>
                  Online
                </div>
              </div>
            </div>
          </div>

          {/* Chat Messages */}
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.map((msg, index) => (
              <div key={index} className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'} `}>
                <div className={`max - w - [80 %] ${msg.type === 'user' ? 'order-2' : 'order-1'} `}>
                  <div
                    className={`rounded - 2xl px - 4 py - 3 ${msg.type === 'user'
                      ? 'bg-[#4318FF] text-white'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-white'
                      } `}
                  >
                    <div className="text-sm">{msg.message}</div>

                    {msg.data?.items && (
                      <div className="mt-3 space-y-2">
                        {msg.data.items.map((item: any, i: number) => (
                          <div key={i} className="p-2 bg-white/10 rounded-lg">
                            <div className="font-semibold text-sm">{item.name}</div>
                            <div className="text-xs opacity-80 mt-1">{item.reason}</div>
                          </div>
                        ))}

                        {/* Mini chart */}
                        <div className="mt-3 bg-white/10 rounded-lg p-2">
                          <div className="text-xs font-semibold mb-2">Expected Demand Spike</div>
                          <ResponsiveContainer width="100%" height={60}>
                            <LineChart data={demandSpike}>
                              <Line
                                type="monotone"
                                dataKey="demand"
                                stroke={msg.type === 'user' ? '#ffffff' : '#4318FF'}
                                strokeWidth={2}
                                dot={false}
                              />
                            </LineChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    )}
                  </div>
                  <div className={`text - xs text - gray - 500 dark: text - gray - 400 mt - 1 ${msg.type === 'user' ? 'text-right' : 'text-left'} `}>
                    {msg.time}
                  </div>
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* Chat Input */}
          <div className="p-4 border-t dark:border-gray-700">
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleSend()}
                placeholder="Ask me anything..."
                className="flex-1 px-4 py-3 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-[#4318FF]"
              />
              <button
                onClick={() => handleSend()}
                className="p-3 bg-[#4318FF] text-white rounded-lg hover:bg-[#3311DD] transition-colors"
              >
                <Send size={20} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
