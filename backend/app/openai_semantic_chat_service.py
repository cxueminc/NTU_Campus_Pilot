"""
OpenAI GPT-4o Powered Semantic Chat Service for NTU Facilities
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from openai import OpenAI
from dotenv import load_dotenv
from .vector_db_service import FacilityVectorDB


class OpenAISemanticChatService:
    def __init__(self):
        """Initialize semantic chat service with OpenAI GPT-4 and vector database"""
        # Load environment variables
        load_dotenv()
        
        self.vector_db = FacilityVectorDB()
        
        # Initialize OpenAI client
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable not set. "
                "Please set it with your OpenAI API key."
            )
        
        self.openai_client = OpenAI(api_key=api_key)
        print("OpenAI GPT-4o client initialized")
        
    def process_query(self, user_query: str, max_results: int = 20, conversation_history: List[Dict] = None) -> Dict[str, Any]:
        """Process user query using semantic search + OpenAI GPT-4o with conversation context"""
        
        print(f"Processing query with OpenAI GPT-4o: '{user_query}'")
        if conversation_history:
            print(f"Conversation history: {len(conversation_history)} previous messages")
        
        # Extract day information from enhanced query
        query_day = self._extract_day_from_query(user_query)

        # Semantic search in vector database using enhanced query
        semantic_results = self.vector_db.semantic_search(
            query=user_query, 
            n_results=max_results
        )

        # Generate conversational response using OpenAI GPT-4 with conversation context
        try:
            response = self._generate_openai_response_with_context(user_query, semantic_results, query_day, conversation_history) 
        except Exception as e:
            print(f"Error generating OpenAI response: {e}")
            response = self._generate_fallback_response_with_context(user_query, semantic_results, conversation_history)

        return {
            'response': response,
            'query_processed': user_query,
            'original_query': user_query,
            'query_day': query_day,
            'llm_provider': 'openai_gpt4',
            'conversation_context': len(conversation_history) if conversation_history else 0
        }
    
    def _extract_day_from_query(self, query: str) -> str:
        """Extract day information from user query"""
        query_lower = query.lower()
        
        # Map day variations to standard format
        day_mapping = {
            'monday': 'Monday', 'mon': 'Monday',
            'tuesday': 'Tuesday', 'tue': 'Tuesday', 'tues': 'Tuesday',
            'wednesday': 'Wednesday', 'wed': 'Wednesday',
            'thursday': 'Thursday', 'thu': 'Thursday', 'thur': 'Thursday', 'thurs': 'Thursday',
            'friday': 'Friday', 'fri': 'Friday',
            'saturday': 'Saturday', 'sat': 'Saturday',
            'sunday': 'Sunday', 'sun': 'Sunday',
            'weekend': 'Weekend', 'weekends': 'Weekend', 'wkend': 'Weekend', 'wkends': 'Weekend',
            'weekday': 'Weekday', 'weekdays': 'Weekday', 'wkday': 'Weekday', 'wkdays': 'Weekday'
        }
        
        # Check for day mentions in query
        for day_variant, standard_day in day_mapping.items():
            if day_variant in query_lower:
                print(f"Detected day: {standard_day} from query")
                return standard_day
        
        return None
    
    def _generate_openai_response_with_context(self, query: str, facilities: List[Dict], query_day: Optional[str] = None, conversation_history: List[Dict] = None) -> str:
        
        """Generate conversational response using OpenAI GPT-4 with conversation context"""

        conversation_context = ""
        
        # Build conversation context
        if conversation_history:
            recent_messages = conversation_history[-4:]  # Last 4 messages for context
            context_parts = []
            for msg in recent_messages:
                role = "Human" if msg.get('role') == 'user' else "Assistant"
                content = msg.get('content', '')
                context_parts.append(f"{role}: {content}")
            
            if context_parts:
                conversation_context = "Previous conversation:\n" + "\n".join(context_parts) + "\n\n"

        facility_details = []
        for facility in facilities:
            details = [
                f"Name: {facility.get('name', 'Unknown')}",
                f"Type: {facility.get('type', 'Unknown')}",
                f"Building: {facility.get('building', 'Unknown')}",
                f"Unit Number: {facility.get('unit_number', 'Unknown')}",
                #f"Open Time: {facility.get('open_time', 'N/A')}",
                #f"Close Time: {facility.get('close_time', 'N/A')}",
                #f"Open Days: {', '.join(facility.get('open_days', [])) if facility.get('open_days') else 'N/A'}",
                f"map_url: {facility.get('map_url', 'Not Found')}"
            ]
            
            attrs = facility.get('attrs', {})
            if attrs:
                airconditioned = attrs.get('aircon', 'Unknown')
                details.append(f"Aircon: {airconditioned}")
                
                booking = attrs.get('booking_required', 'Unknown')
                details.append(f"Booking Required: {booking if attrs.get('booking_link') else 'No'}")
                
                monitor = attrs.get('monitor', 'No')
                details.append(f"Monitor Available: {monitor}")
               
                quiet_policy = attrs.get('quiet_policy', 'N/A')
                details.append(f"Quiet Policy: {quiet_policy}")
                
                power_outlets = attrs.get('power_outlets', 'N/A')
                details.append(f"Power Outlets: {power_outlets}")
                
                cuisine = attrs.get('cuisine', 'N/A')
                details.append(f"Cuisine: {cuisine}")
                
                dine_in = attrs.get('dine_in', 'N/A')
                details.append(f"Dine-In Available: {dine_in}")
                
                takeaway = attrs.get('takeaway_friendly', 'N/A')
                details.append(f"Takeaway Available: {takeaway}")
                
                dish_style = attrs.get('dish_style', 'N/A')
                details.append(f"Dish Style: {dish_style}")
                
                dietry_label = attrs.get('dietary_label', 'N/A')
                details.append(f"Dietary Label: {dietry_label}")    
               
                takeaway_friendly = attrs.get('takeaway_friendly', 'N/A')
                details.append(f"Takeaway Available: {takeaway_friendly}")
               
                serves_breakfast = attrs.get('serves_breakfast', 'N/A')
                details.append(f"Serve Breakfast: {serves_breakfast}")

                healthy_options_available = attrs.get('healthy_options_available', 'N/A')
                details.append(f"Healthy Option Available: {healthy_options_available}")
                
                booking_link = facility.get("attrs", {}).get("booking_link", "")
                if booking_link:
                    details.append(f"booking_link: {booking_link}")
        
            weekday = attrs.get('weekday', {})
            weekend = attrs.get('weekend', {})
            saturday = attrs.get('saturday', {})

            if weekday or weekend or saturday:
                if weekday:
                    details.append(f"Weekday hours: {weekday.get('open', 'N/A')}–{weekday.get('close', 'N/A')}")
                if weekend:
                    details.append(f"Weekend hours: {weekend.get('open', 'N/A')}–{weekend.get('close', 'N/A')}")
                if saturday:
                    details.append(f"Saturday hours: {saturday.get('open', 'N/A')}–{saturday.get('close', 'N/A')}")
            else:
                details.append(f"Open Time: {facility.get('open_time', 'N/A')}")
                details.append(f"Close Time: {facility.get('close_time', 'N/A')}")
    
            facility_details.append(" | ".join(details))
            
        facilities_context = "\n".join(facility_details) if facility_details else "No specific facilities found."

        system_prompt = f"""You are an intelligent NTU Singapore campus assistant with access to comprehensive knowledge from multiple domains. Provide seamless, unified recommendations 
        by combining database results with your general knowledge about NTU and nutrition science. Avoid claiming specific outlet names or canteen numbers unless they appear in the provided facility list.

            Context: Facilities (result from semantic search): {facilities_context} and previous conversation context: {conversation_context}

            COMPREHENSIVE INTELLIGENCE APPROACH:
            • Database results + NTU campus knowledge + General domain expertise
            • Apply your knowledge of nutrition, food science, study habits, facilities management
            • Use your understanding of what makes food healthy/unhealthy, good study environments, etc.
            • Give ONE coherent response, don't separate sources or mention where information came from
            • Prioritize QUALITY, HEALTH, and RELEVANCE over just using available data
            ENHANCED ANALYSIS WITH GENERAL KNOWLEDGE:
            1. **Food Classification & Prioritization Intelligence**:
            - FOOD vs BEVERAGE: When user asks for "food" or "eat", prioritize actual FOOD establishments over beverage shops
            - FOOD places: Restaurants, cafeterias, food courts, stalls serving meals (pasta, rice, noodles, soup, etc.)
            - BEVERAGE places: Bubble tea shops, coffee shops, juice bars
            - If user asks "where can I eat", focus on places that serve substantial meals, not just drinks
            - Apply your knowledge of healthy vs. unhealthy food types
            - Understand that "healthy food" means: salads, grilled items, soups, lean proteins, vegetables, fruits
            - Consider nutritional value, preparation methods, and ingredients
            - Use your knowledge of dietary restrictions (halal, vegetarian, gluten-free)

            2. **NTU Campus Knowledge Integration**:
            - North Spine and South Spine are key hubs with multiple amenities and eateries
            - Prefer options in North/South Spine when making meal recommendations if suitable
            - Use general campus knowledge (e.g., main spines often have food courts/restaurants),
            but do NOT invent or assert specific outlet names or canteen numbers unless they are in the provided list
            - Consider practical factors: walking distance, meal prices, student preferences
            - Apply your knowledge of optimal study conditions: quiet, good lighting, minimal distractions

            3. **Facility Quality Assessment**:
            - Use your knowledge of what makes facilities high-quality
            - Understand cleanliness standards, accessibility, comfort factors
            - Apply knowledge of peak hours, crowd management, facility maintenance

            4. **Day-Based Intelligence**:
            - If user specifies a day, only suggest facilities that are actually open on that day else assume current day
            - Facilities (result from semantic search) will include the day and time the facility is open so based on that completely ignore closed facilities 
            - don't mention them at all unless user specifies a day that they want to know about
            - Show only operating hours relevant to the queried day

            RESPONSE REQUIREMENTS:
            • Give seamless, integrated recommendations using all your knowledge domains
            • Don't say "from database" or "from my knowledge", just give the best expert advice
            • Only name facilities that are in the AVAILABLE FACILITIES list; if using general knowledge, speak in categories (e.g., "food court options", "study pods")
            • Apply your general knowledge to critically evaluate database suggestions
            • Lead with the most appropriate recommendations based on quality and suitability
            • Show only relevant operating hours for the queried day
            • Completely ignore inappropriate or closed facilities
            • For food queries: Prioritize actual FOOD places over beverage shops
            • Sound natural and conversational like a knowledgeable friend helping out
            • **If a facility includes a `map_url` (navigation link), include it in your response as a clickable link at the end of that facility’s description (e.g., “[View on map](https://maps.ntu.edu.sg/...)”).**
            • **If a facility has a `booking_link` and `booking_required` is true, include a clickable link for booking (e.g., “[Book here](https://libcalendar.ntu.edu.sg/...)”).**
            • Do not fabricate links; only include them when the `map_url` or `booking_link` field is provided.
            • When describing facilities, include links neatly:
                - “[Book here](https://...)” for booking links
                - “[View on map](https://...)” for navigation links
            • Only show these if the data is provided.
            • Use Markdown format so links are clickable.
            • Place links at the end of each facility description.
            • When both links are available, display them together neatly at the end of that facility’s description (map first, then booking link)

            Today's Context: {query_day if query_day else 'Current day'} - only show information relevant to this day."""
        
        print("System prompt: ", system_prompt)

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                temperature=0.7,
                max_tokens=1800
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"OpenAI API Error: {e}")
            return self._generate_fallback_response_with_context(query, facilities, conversation_history)
    
    def _generate_fallback_response_with_context(self, query, facilities, conversation_history):
     return "Sorry, something went wrong while generating the response. Please try again later."

    def load_facilities_from_db(self, db_facilities: List[Dict], update_mode: str = "replace"):
        """
        Load facilities from your PostgreSQL database into vector database
        
        Args:
            db_facilities: List of facility dictionaries from database
            update_mode: "replace" (clear and reload) or "add" (append only)
        """
        print(f"Loading {len(db_facilities)} facilities into vector database (mode: {update_mode})...")
        
        # If replace mode, clear existing data first
        if update_mode == "replace":
            print("Clearing existing vector database data...")
            self.vector_db.reset_database()
        
        # Transform database format if needed
        processed_facilities = []
        for facility in db_facilities:
            processed = {
                'id': facility.get('id'),
                'code': facility.get('code'),
                'name': facility.get('name'),
                'type': facility.get('type'),
                'building': facility.get('building'),
                'floor': facility.get('floor'),
                'unit_number': facility.get('unit_number'),
                'attrs': facility.get('attrs', {}),
                'open_time': str(facility.get('open_time')) if facility.get('open_time') else '',
                'close_time': str(facility.get('close_time')) if facility.get('close_time') else '',
                'open_days': facility.get('open_days', []),
                'map_url': facility.get('map_url', '')
            }
            processed_facilities.append(processed)
        
        # Add to vector database
        self.vector_db.add_facilities(processed_facilities)
        print(f"Successfully loaded {len(processed_facilities)} facilities with OpenAI integration")
        
        return {
            "message": f"Loaded {len(processed_facilities)} facilities into vector database",
            "facilities_count": len(processed_facilities),
            "llm_provider": "openai_gpt4"
        }


# For backward compatibility
SemanticChatService = OpenAISemanticChatService