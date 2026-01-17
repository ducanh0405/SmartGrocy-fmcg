import { GoogleGenerativeAI } from '@google/generative-ai';
import { loadInventoryRecommendations, loadPricingRecommendations } from './dataLoader';

// Initialize Gemini (User will need to set VITE_GEMINI_API_KEY in .env)
// If not found, it will gracefully degrade to mock or prompt user.
const API_KEY = import.meta.env.VITE_GEMINI_API_KEY;

let genAI: GoogleGenerativeAI | null = null;
let model: any = null;

if (API_KEY) {
    genAI = new GoogleGenerativeAI(API_KEY);
    model = genAI.getGenerativeModel({ model: "gemini-pro" });
}

export interface AICopilotResponse {
    message: string;
    data?: any;
}

export const generateAIResponse = async (userMessage: string): Promise<AICopilotResponse> => {
    // If no API key, use fallback "Mock" logic but enhanced
    if (!model) {
        console.warn("Gemini API Key not found. Using fallback mock logic.");
        return fallbackResponse(userMessage);
    }

    try {
        // 1. Gather context from current data (Optimized: only fetch relevant summaries)
        const inventory = await loadInventoryRecommendations();
        const pricing = await loadPricingRecommendations();

        const inventoryContext = `
      Inventory Summary:
      - Total Recommendations: ${inventory.recommendations.length}
      - Generated Date: ${inventory.generated_date}
      - Top Critical Items: ${inventory.recommendations.filter((i: any) => i.priority === 'HIGH_RISK').slice(0, 5).map((i: any) => `${i.product_name} (${i.recommendation})`).join(', ')}
    `;

        const pricingContext = `
      Pricing Summary:
      - Total Strategies: ${pricing.pricing_strategies.length}
      - Top Opportunities: ${pricing.pricing_strategies.filter(s => s.strategy !== 'MAINTAIN').slice(0, 5).map(s => `${s.product_name} (Rec: ${s.strategy} to $${s.recommended_price})`).join(', ')}
    `;

        // 2. Construct Prompt
        const prompt = `
      You are SmartGrocy AI, an intelligent assistant for a retail manager.
      Use the following context to answer the user's question clearly and concisely.
      
      Context:
      ${inventoryContext}
      ${pricingContext}

      User Question: "${userMessage}"

      Response (keep it professional and actionable):
    `;

        // 3. Call Gemini
        const result = await model.generateContent(prompt);
        const response = await result.response;
        const text = response.text();

        return {
            message: text,
            // In a real implementation, we could ask Gemini to return JSON to populate specific UI cards
        };

    } catch (error) {
        console.error("Gemini API Error:", error);
        return {
            message: "I encountered an error connecting to my brain. Please try again later. (Error: API Connection Failed)"
        };
    }
};

// Fallback logic (Enhanced Mock)
const fallbackResponse = async (message: string): Promise<AICopilotResponse> => {
    await new Promise(resolve => setTimeout(resolve, 1000)); // Simulate latency

    const lowerMsg = message.toLowerCase();

    if (lowerMsg.includes('price') || lowerMsg.includes('pricing')) {
        return {
            message: "I've analyzed the pricing strategies. There are opportunities to increase margins.",
            data: {
                items: [
                    { name: '1. Premium Coffee', reason: 'Competitor raised price by 5%' },
                    { name: '2. Organic Bananas', reason: 'High demand, low elasticity' },
                ]
            }
        };
    } else if (lowerMsg.includes('stock') || lowerMsg.includes('inventory')) {
        return {
            message: "Inventory check complete. Critical items detected:",
            data: {
                items: [
                    { name: '1. Instant Noodles', reason: 'Stock at 35%, demand spike expected' },
                    { name: '2. Flashlights', reason: 'Storm preparation' },
                ]
            }
        };
    }

    return {
        message: "I can help with Inventory and Pricing. (Note: Set VITE_GEMINI_API_KEY for full AI capabilities)"
    };
};
