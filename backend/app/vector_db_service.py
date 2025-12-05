"""
Vector Database Service for NTU Facilities Semantic Search
"""

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import json
import os
from typing import List, Dict, Any, Optional
import numpy as np

class FacilityVectorDB:
    def __init__(self, persist_directory: str = "./chroma_db"):
        """Initialize ChromaDB with persistent storage"""
        
        # Initialize ChromaDB 
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Initialize sentence transformer model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="ntu_facilities",
            metadata={"description": "NTU Facilities with semantic search capabilities"}
        )
        
        print(f"Vector DB initialized. Collection size: {self.collection.count()}")
    
    def create_facility_document(self, facility: Dict[str, Any]) -> str:
        """Create a rich text document for each facility for better semantic search"""

        name = facility.get('name', '')
        facility_type = facility.get('type', '')
        building = facility.get('building', '')
        floor = facility.get('floor', '')
        unit = facility.get('unit_number', '')
        attrs = facility.get('attrs', {})

        attribute_descriptions = []

        # === Common attributes ===
        if attrs.get('aircon'):
            attribute_descriptions.append("air conditioning available")
        if attrs.get('dine_in'):
            attribute_descriptions.append("dine-in seating available")
        if attrs.get('takeaway_friendly'):
            attribute_descriptions.append("takeaway friendly")
        if attrs.get('healthy_options_available'):
            attribute_descriptions.append("healthy options available")

        # === FOOD FACILITIES ===
        if facility_type == 'food':
            if attrs.get('serves_breakfast'):
                attribute_descriptions.append("serves breakfast")
            if attrs.get('dietary_label'):
                attribute_descriptions.append(f"dietary labels: {', '.join(attrs['dietary_label'])}")
            if attrs.get('cuisine'):
                attribute_descriptions.append(f"cuisine types: {', '.join(attrs['cuisine'])}")
            if attrs.get('dish_style'):
                attribute_descriptions.append(f"dish styles: {', '.join(attrs['dish_style'])}")

        # === BEVERAGE FACILITIES ===
        elif facility_type == 'beverage':
            if attrs.get('dietary_label'):
                attribute_descriptions.append(f"dietary labels: {', '.join(attrs['dietary_label'])}")
            if attrs.get('beverage_types'):
                attribute_descriptions.append(f"beverages served: {', '.join(attrs['beverage_types'])}")
            if attrs.get('caffeine_options'):
                attribute_descriptions.append("contains caffeinated drinks")
            if attrs.get('caffeine_free_options'):
                attribute_descriptions.append("offers caffeine-free drinks")

        # === STUDY AREA ===
        elif facility_type == 'study_area':
            if attrs.get('seating'):
                attribute_descriptions.append(f"seating types: {', '.join(attrs['seating'])}")
            if attrs.get('capacity'):
                attribute_descriptions.append(f"capacity: {attrs['capacity']} people")
            if attrs.get('quiet_policy'):
                attribute_descriptions.append(f"quiet policy: {attrs['quiet_policy']}")
            if attrs.get('booking_required'):
                attribute_descriptions.append("booking required or reservation needed")
            if attrs.get('amenities'):
                attribute_descriptions.append(f"amenities: {', '.join(attrs['amenities'])}") 

        # === DISCUSSION AREA ===
        elif facility_type == 'discussion_area':
            if attrs.get('capacity'):
                attribute_descriptions.append(f"capacity: {attrs['capacity']} people")
            if attrs.get('power_outlets'):
                attribute_descriptions.append("power outlets available")
            if attrs.get('equipment'):
                attribute_descriptions.append(f"equipment: {', '.join(attrs['equipment'])}")
            if attrs.get('booking_required'):
                attribute_descriptions.append("booking required or reservation needed")

        # === TOILET ===
        elif facility_type == 'toilet':
            gender_info = []
            if attrs.get('gents'):
                gender_info.append("gents")
            if attrs.get('ladies'):
                gender_info.append("ladies")
            if gender_info:
                attribute_descriptions.append(f"for {', '.join(gender_info)} use")
            if attrs.get('handicapped'):
                attribute_descriptions.append("accessible for handicapped users")
            if attrs.get('shower'):
                attribute_descriptions.append("includes shower facilities")

        # Opening hours
        # open_days = facility.get('open_days', [])
        # open_time = facility.get('open_time', '')
        # close_time = facility.get('close_time', '')
        # schedule_desc = ""
        # if open_days and open_time and close_time:
        #     days_str = ", ".join(open_days)
        #     schedule_desc = f"Open {days_str} from {open_time} to {close_time}"
        attrs = facility.get('attrs', {})
        weekday_hours = attrs.get('weekday', {})
        weekend_hours = attrs.get('weekend', {})
        saturday_hours = attrs.get('saturday', {})

        # Flatten schedule into text
        schedule_desc = []
        if weekday_hours:
            schedule_desc.append(f"Weekdays: {weekday_hours.get('open','N/A')}–{weekday_hours.get('close','N/A')}")
        if weekend_hours:
            schedule_desc.append(f"Saturday: {weekend_hours.get('open','N/A')}–{weekend_hours.get('close','N/A')}")
        if saturday_hours:
            schedule_desc.append(f"Sunday: {saturday_hours.get('open','N/A')}–{saturday_hours.get('close','N/A')}")
        schedule_desc = "; ".join(schedule_desc)

        # Booking and map data
        map_url = facility.get('map_url')
        booking_link = attrs.get('booking_link')
        booking_required = attrs.get('booking_required', False)

        # Create descriptive document
        document_parts = [
            f"Facility Name: {name}",
            f"Type: {facility_type}",
            f"Location: {building}"
        ]
        if floor:
            document_parts.append(f"Floor: {floor}")
        if unit:
            document_parts.append(f"Unit: {unit}")
        if attribute_descriptions:
            document_parts.append(f"Features: {', '.join(attribute_descriptions)}")
        if schedule_desc:
            document_parts.append(schedule_desc)
        if map_url:
            document_parts.append(f"Map available at: {map_url}")
        if booking_required:
            document_parts.append("Booking required. Reservation recommended.")
            if booking_link:
                document_parts.append(f"Booking link: {booking_link}")

        # Contextual sentence for embedding relevance
        if facility_type == 'study_area':
            document_parts.append("Perfect for studying, reading, research, homework, and academic work.")
            if "breakout room" in name.lower():
                document_parts.append(
                    "This study area is located at South Spine. It is a quiet, air-conditioned space suitable for both individual and group study. "
                    "It allows discussions, offers power outlets, and may require booking. Ideal for students seeking a comfortable study environment."
                )
        elif facility_type == 'discussion_area':
            document_parts.append("Ideal for group discussions, meetings, teamwork, and presentations.")
        elif facility_type == 'food':
            document_parts.append("Food and dining options, restaurant, meals, eating.")
        elif facility_type == 'beverage':
            document_parts.append("Drinks, coffee, tea, beverages, refreshments.")
        elif facility_type == 'toilet':
            document_parts.append("Restroom and hygiene facilities available.")

        return ". ".join(document_parts)

    
    def add_facilities(self, facilities: List[Dict[str, Any]]):
        """Add facilities to vector database"""
        print(f"Adding {len(facilities)} facilities to vector database...")
        
        # Prepare documents and metadata
        documents = []
        metadatas = []
        ids = []
        
        for facility in facilities:
            try:
                # Create semantic document
                document = self.create_facility_document(facility)
                documents.append(document)
            except Exception as e:
                print(f"Skipped facility {facility.get('name')} due to error: {e}")
            
            # Store complete facility data as metadata (handle None values)
            metadata = {
                'id': str(facility.get('id') or ''),
                'name': str(facility.get('name') or ''),
                'type': str(facility.get('type') or ''),
                'building': str(facility.get('building') or ''),
                'floor': str(facility.get('floor') or ''),
                'unit_number': str(facility.get('unit_number') or ''),
                #'open_time': str(facility.get('open_time') or ''),
                #'close_time': str(facility.get('close_time') or ''),
                #'open_days': json.dumps(facility.get('open_days') or []),
                'attrs': json.dumps(facility.get('attrs') or {}),
                'code': str(facility.get('code') or ''),
                'map_url': str(facility.get('map_url') or '')
            }
            metadatas.append(metadata)
            ids.append(f"facility_{facility.get('id', len(ids))}")
        
        # Add to ChromaDB & convert data into vectors
        self.collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"Added {len(facilities)} facilities. Total in DB: {self.collection.count()}")
    
    def semantic_search(self, query: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """Perform semantic search on facilities"""
        print(f"Performing semantic search for: '{query}'")
        
        # Query the vector database
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        print(f"Raw search results: {results}")
        # Process results
        facilities = []
        if results['metadatas'] and results['metadatas'][0]:
            for i, metadata in enumerate(results['metadatas'][0]):
                distance = results['distances'][0][i]
                
                # Reconstruct facility object
                facility = {
                    'id': int(metadata['id']),
                    'name': metadata['name'],
                    'type': metadata['type'].replace('_', ' '),  # Replace underscores with spaces
                    'building': metadata['building'],
                    'floor': metadata['floor'],
                    'unit_number': metadata['unit_number'],
                    #'open_time': metadata['open_time'],
                    #'close_time': metadata['close_time'],
                    #'open_days': json.loads(metadata['open_days']),
                    'attrs': json.loads(metadata['attrs']),
                    'code': metadata['code'],
                    'map_url': metadata['map_url'],
                    'distance': distance,  # Use distance directly
                    'matched_text': results['documents'][0][i]
                }
                facilities.append(facility)
        
        print(f"Found {len(facilities)} semantic matches")
        return facilities
    
    def update_facility(self, facility: Dict[str, Any]):
        """Update a single facility in the vector database"""
        facility_id = f"facility_{facility.get('id')}"
        
        # Create document
        document = self.create_facility_document(facility)
        
        # Create metadata
        metadata = {
            'id': str(facility.get('id', '')),
            'name': facility.get('name', ''),
            'type': facility.get('type', ''),
            'building': facility.get('building', ''),
            'floor': str(facility.get('floor', '')),
            'unit_number': facility.get('unit_number', ''),
            #'open_time': str(facility.get('open_time', '')),
            #'close_time': str(facility.get('close_time', '')),
            #'open_days': json.dumps(facility.get('open_days', [])),
            'attrs': json.dumps(facility.get('attrs', {})),
            'code': facility.get('code', ''),
            'map_url': facility.get('map_url', '')
        }
        
        # Update in ChromaDB
        self.collection.update(
            ids=[facility_id],
            documents=[document],
            metadatas=[metadata]
        )
        
        print(f"Updated facility: {facility.get('name')}")
    
    def delete_facility(self, facility_id: int):
        """Delete a facility from vector database"""
        self.collection.delete(ids=[f"facility_{facility_id}"])
        print(f"Deleted facility ID: {facility_id}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector database"""
        
        try:
            count = self.collection.count() or 0
            sample = self.collection.peek(limit=5) or {'metadatas': []} 
            
            metadatas = sample.get('metadatas', [])
            sample_names = []
            if metadatas and isinstance(metadatas, list):
                sample_names = [m.get('name', 'Unnamed') for m in metadatas if isinstance(m, dict)]

            return {
                'total_facilities': count,
                'collection_name': self.collection.name,
                'sample_facilities': sample_names
            }
        except Exception as e:
            print(f"Error retrieving collection stats: {e}")
            raise e
    
    def reset_database(self):
        """Clear all data from the vector database"""
        self.client.delete_collection("ntu_facilities")
        self.collection = self.client.get_or_create_collection(
            name="ntu_facilities",
            metadata={"description": "NTU Facilities with semantic search capabilities"}
        )
        print("Vector database reset complete")

def initialize_vector_db() -> FacilityVectorDB:
    """Initialize and return vector database instance"""
    return FacilityVectorDB()

def load_facilities_to_vector_db(vector_db: FacilityVectorDB, facilities_data: List[Dict]):
    """Load facilities from your PostgreSQL data into vector database"""
    vector_db.add_facilities(facilities_data)

if __name__ == "__main__":
    # Test vector database
    print("Testing Vector Database")
    
    # Sample facility data
    sample_facilities = [
        {
            'id': 1,
            'name': 'Lee Wee Nam Library',
            'type': 'study_area',
            'building': 'North Spine',
            'floor': 3,
            'attrs': {'aircon': True, 'quiet_zone': True, 'outlet': True, 'monitor': True},
            'open_days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
            'open_time': '08:30:00',
            'close_time': '21:30:00'
        },
        {
            'id': 2,
            'name': 'Each a Cup',
            'type': 'food',
            'building': 'North Spine',
            'floor': 1,
            'attrs': {'halal': True, 'dine_in': True},
            'open_days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
            'open_time': '09:00:00',
            'close_time': '21:00:00'
        }
    ]
    
    # Initialize and test
    vector_db = FacilityVectorDB()
    vector_db.add_facilities(sample_facilities)
    
    # Test semantic search
    test_queries = [
        "I need a quiet place to study",
        "Where can I get food?",
        "Study space with computers",
        "Halal dining options"
    ]
    
    for query in test_queries:
        print(f"\nQuery: '{query}'")
        results = vector_db.semantic_search(query, n_results=2)
        for result in results:
            print(f"{result['name']} - Score: {result['semantic_score']:.3f}")