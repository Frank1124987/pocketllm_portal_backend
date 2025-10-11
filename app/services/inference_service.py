"""Inference Service - Simulated LLM inference"""
import time

class InferenceService:
    @staticmethod
    def generate_response(messages, parameters=None):
        """
        Simulate LLM inference
        
        Args:
            messages: List of messages in format [{"role": "...", "content": "..."}]
            parameters: Dict with temperature, maxTokens, etc.
        """
        if parameters is None:
            parameters = {}
        
        # Simulate inference delay based on conversation length
        base_delay = 1.0
        history_factor = len(messages) * 0.05
        inference_delay = base_delay + history_factor + 0.5  # Add randomness
        
        time.sleep(inference_delay)
        
        # Extract last user message for context-aware responses
        last_user_message = ""
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                last_user_message = msg.get('content', '').lower()
                break
        
        # Get system message if present
        system_message = ""
        for msg in messages:
            if msg.get('role') == 'system':
                system_message = msg.get('content', '')
                break
        
        # Context-aware response patterns
        responses = {
            'hello': 'Hello! Thanks for reaching out. How can I assist you today?',
            'hi': 'Hi there! What can I help you with?',
            'what is': 'That\'s a great question! Let me explain what that is.',
            'how': 'That\'s a good question! Here\'s how you can approach this:',
            'help': 'I\'d be happy to help! Could you tell me more about what you need?',
            'thanks': 'You\'re very welcome! Feel free to ask me anything else.',
            'thank': 'You\'re welcome! Is there anything else I can help you with?',
            'goodbye': 'Goodbye! It was nice talking with you. Have a great day!',
            'bye': 'Bye! Feel free to reach out anytime. Take care!',
        }
        
        # Find matching response
        response = None
        for key, value in responses.items():
            if key in last_user_message:
                response = value
                break
        
        # If no specific match, generate context-aware response
        if not response:
            user_count = sum(1 for msg in messages if msg.get('role') == 'user')
            response = f"I received your message. This is message {user_count} in our conversation.\n\n"
            response += f"Your message: \"{last_user_message[:60]}...\"\n\n"
            response += "This is a simulated response from a lightweight LLM running on CPU. "
            response += "In production, this would use the actual model inference with proper context understanding. "
            response += f"I'm operating with this system instruction: \"{system_message[:60]}...\""
        
        return response
