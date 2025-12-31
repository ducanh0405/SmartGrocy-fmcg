'use client';

import React from 'react';

interface ChatMessageProps {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export default function ChatMessage({ role, content, timestamp }: ChatMessageProps) {
  const isUser = role === 'user';

  return (
    <div className={isUser ? 'flex mb-4 justify-end' : 'flex mb-4 justify-start'}>
      {!isUser && (
        <div className="flex-shrink-0 w-9 h-9 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 flex items-center justify-center text-white text-lg mr-2 mt-1">
          🤖
        </div>
      )}
      <div className={isUser ? 'max-w-[80%] rounded-2xl px-4 py-3 bg-blue-600 text-white' : 'max-w-[80%] rounded-2xl px-4 py-3 bg-gradient-to-r from-gray-100 to-gray-50 text-gray-900'}>
        {!isUser && (
          <div className="text-xs font-semibold text-indigo-600 mb-1">System Bot</div>
        )}
        <div className="text-sm whitespace-pre-wrap">{content}</div>
        <div className={isUser ? 'text-xs mt-1 text-blue-100' : 'text-xs mt-1 text-gray-400'}>
          {new Date(timestamp).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
}