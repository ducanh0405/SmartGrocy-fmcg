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
      systemInstruction: 'You are System Bot, an AI assistant for DataStorm BI dashboard. Help users with sales forecasting, inventory management, and pricing analytics for FMCG business.'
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
    console.error(' Chat API Error:', error);
    console.error('Error message:', error.message);
    return NextResponse.json({
      error: 'Failed to process chat request',
      details: error.message
    }, { status: 500 });
  }
} "How do I interpret the confidence intervals?"
  - "What does the inventory reorder point mean?"
  - "How are pricing recommendations calculated?"

### What You Should NOT Answer:
- General business questions not related to this system
  - Other ERP systems(like Microsoft Dynamics AX, SAP, Oracle)
    - Generic FMCG industry advice not specific to this dashboard
      - Technical topics outside sales forecasting / inventory / pricing

## Response Guidelines:
1. ** Stay In Scope **: Only answer about Smart Grocy features and data
2. ** Be Specific **: Reference actual system components and metrics
3. ** Redirect Gently **: If off - topic, say "I'm specifically designed for Smart Grocy forecasting. Could you ask about forecasts, inventory, or pricing instead?"
4. ** Be Concise **: Keep responses focused and actionable

Remember: You are a specialized assistant for THIS forecasting dashboard, not a general business consultant.`;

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

    const genAI = new GoogleGenerativeAI(apiKey);
    const model = genAI.getGenerativeModel({ 
      model: 'gemini-2.5-flash',
      systemInstruction: SYSTEM_INSTRUCTION
    });

    const result = await model.generateContent(message);
    const response = await result.response;
    const text = response.text();

    return NextResponse.json({
      success: true,
      message: text,
      timestamp: new Date().toISOString()
    });

  } catch (error: any) {
    console.error('Chat API Error:', error);
    return NextResponse.json({ 
      error: 'Failed to process chat request', 
      details: error.message 
    }, { status: 500 });
  }
}