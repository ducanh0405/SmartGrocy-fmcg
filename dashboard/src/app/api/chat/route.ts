import { NextResponse } from 'next/server';
import { GoogleGenerativeAI } from '@google/generative-ai';

export const runtime = 'nodejs';

export async function POST(request: Request) {
  try {
    const { message } = await request.json();

    if (!message) {
      return NextResponse.json({ error: 'Message is required' }, { status: 400 });
    }

    const apiKey = process.env.GOOGLE_AI_API_KEY;
    if (!apiKey) {
      return NextResponse.json({ error: 'API key not configured' }, { status: 500 });
    }

    console.log('Initializing Gemini 2.5 Flash...');
    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({
      model: 'gemini-2.5-flash',
      systemInstruction: 'You are System Bot, an AI assistant for Smart Grocy dashboard. Help users with sales forecasting, inventory management, pricing analytics, and market basket analysis for FMCG retail business.'
    });

    console.log('Sending message to Gemini...');
    const result = await model.generateContent(message);
    const response = await result.response;
    const text = response.text();

    console.log(' Response received successfully');

    return NextResponse.json({
      success: true,
      message: text,
      timestamp: new Date().toISOString()
    });

  } catch (error: any) {
    console.error('Chat API Error:', error);
    console.error('Error message:', error.message);
    return NextResponse.json({
      error: 'Failed to process chat request',
      details: error.message
    }, { status: 500 });
  }
}