"""Firebase Service - Handles Firebase Authentication and Firestore operations"""
import firebase_admin
from firebase_admin import credentials, auth, firestore
from dotenv import load_dotenv
import os
import json

class FirebaseService:
    def __init__(self):
        """Initialize Firebase Admin SDK"""
        self.db = None
        self.auth = None
        self._initialize_firebase()
    
    def _initialize_firebase(self):
        """Initialize Firebase with credentials"""
        try:
            load_dotenv()
            # Check if already initialized
            if not firebase_admin._apps:
                # Try to get credentials from environment or file
                cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH', 'firebase-credentials.json')
                # print("------------------------",cred_path)
                if os.path.exists(cred_path):
                    cred = credentials.Certificate(cred_path)
                else:
                    # Try to get from environment variable (JSON string)
                    cred_json = os.getenv('FIREBASE_CREDENTIALS')
                    if cred_json:
                        cred_dict = json.loads(cred_json)
                        cred = credentials.Certificate(cred_dict)
                    else:
                        print("WARNING: Firebase credentials not found. Using default.")
                        # For development, you can use default credentials
                        cred = credentials.ApplicationDefault()
                
                firebase_admin.initialize_app(cred)
            
            self.db = firestore.client()
            self.auth = auth
            print("✓ Firebase initialized successfully")
            
        except Exception as e:
            print(f"ERROR: Failed to initialize Firebase: {e}")
            raise
    
    # ============================================
    # AUTHENTICATION METHODS
    # ============================================
    
    def verify_token(self, id_token):
        """
        Verify Firebase ID token
        
        Args:
            id_token: Firebase ID token from frontend
            
        Returns:
            dict: User information {uid, email, ...}
        """
        try:
            decoded_token = self.auth.verify_id_token(id_token)
            return {
                'uid': decoded_token['uid'],
                'email': decoded_token.get('email'),
                'email_verified': decoded_token.get('email_verified', False),
                'name': decoded_token.get('name', ''),
                'picture': decoded_token.get('picture', '')
            }
        except Exception as e:
            print(f"Token verification failed: {e}")
            return None
    
    def get_user(self, uid):
        """Get user by UID"""
        try:
            user = self.auth.get_user(uid)
            return {
                'uid': user.uid,
                'email': user.email,
                'email_verified': user.email_verified,
                'display_name': user.display_name,
                'photo_url': user.photo_url,
                'disabled': user.disabled
            }
        except Exception as e:
            print(f"Error getting user: {e}")
            return None
    
    # ============================================
    # USER MANAGEMENT (FIRESTORE)
    # ============================================
    
    def create_or_update_user(self, uid, user_data):
        """
        Create or update user document in Firestore
        
        Args:
            uid: User ID
            user_data: dict with user information
        """
        try:
            user_ref = self.db.collection('users').document(uid)
            
            # Check if user exists
            user_doc = user_ref.get()
            
            if user_doc.exists:
                # Update existing user
                user_ref.update({
                    'last_login': firestore.SERVER_TIMESTAMP,
                    'email': user_data.get('email'),
                    'name': user_data.get('name', ''),
                })
            else:
                # Create new user
                user_ref.set({
                    'uid': uid,
                    'email': user_data.get('email'),
                    'name': user_data.get('name', ''),
                    'created_at': firestore.SERVER_TIMESTAMP,
                    'last_login': firestore.SERVER_TIMESTAMP,
                    'session_ids': []
                })
            
            return True
        except Exception as e:
            print(f"Error creating/updating user: {e}")
            return False
    
    def get_user_profile(self, uid):
        """Get user profile from Firestore"""
        try:
            user_ref = self.db.collection('users').document(uid)
            user_doc = user_ref.get()
            
            if user_doc.exists:
                return user_doc.to_dict()
            return None
        except Exception as e:
            print(f"Error getting user profile: {e}")
            return None
    
    # ============================================
    # SESSION MANAGEMENT (FIRESTORE)
    # ============================================
    
    def create_session(self, uid, session_id):
        """
        Create a new session for a user
        
        Args:
            uid: User ID
            session_id: Session ID
        """
        try:
            # Create session document
            session_ref = self.db.collection('sessions').document(session_id)
            session_ref.set({
                'sessionId': session_id,
                'user_id': uid,
                'created_at': firestore.SERVER_TIMESTAMP,
                'last_accessed_at': firestore.SERVER_TIMESTAMP,
                'messages': []
            })
            
            # Add session ID to user's session list
            user_ref = self.db.collection('users').document(uid)
            user_ref.update({
                'session_ids': firestore.ArrayUnion([session_id])
            })
            
            return True
        except Exception as e:
            print(f"Error creating session: {e}")
            return False
    
    def get_session(self, session_id):
        """Get session by ID"""
        try:
            session_ref = self.db.collection('sessions').document(session_id)
            session_doc = session_ref.get()
            
            if session_doc.exists:
                data = session_doc.to_dict()
                # Convert Firestore timestamps to ISO format
                if 'created_at' in data and data['created_at']:
                    data['created_at'] = data['created_at'].isoformat()
                if 'last_accessed_at' in data and data['last_accessed_at']:
                    data['last_accessed_at'] = data['last_accessed_at'].isoformat()
                return data
            return None
        except Exception as e:
            print(f"Error getting session: {e}")
            return None
    
    def get_user_sessions(self, uid):
        """Get all sessions for a user"""
        try:
            sessions_ref = self.db.collection('sessions')
            query = sessions_ref.where('user_id', '==', uid).order_by('last_accessed_at', direction=firestore.Query.DESCENDING)
            
            sessions = []
            for doc in query.stream():
                data = doc.to_dict()
                # Convert timestamps
                if 'created_at' in data and data['created_at']:
                    data['created_at'] = data['created_at'].isoformat()
                if 'last_accessed_at' in data and data['last_accessed_at']:
                    data['last_accessed_at'] = data['last_accessed_at'].isoformat()
                sessions.append(data)
            
            return sessions
        except Exception as e:
            print(f"Error getting user sessions: {e}")
            return []
    
    def add_message_to_session(self, session_id, message):
        """Add a message to a session"""
        try:
            session_ref = self.db.collection('sessions').document(session_id)
            
            # Update session with new message and timestamp
            session_ref.update({
                'messages': firestore.ArrayUnion([message]),
                'last_accessed_at': firestore.SERVER_TIMESTAMP
            })
            
            return True
        except Exception as e:
            print(f"Error adding message to session: {e}")
            return False
    
    def get_session_messages(self, session_id):
        """Get all messages in a session"""
        try:
            session = self.get_session(session_id)
            if session:
                return session.get('messages', [])
            return []
        except Exception as e:
            print(f"Error getting session messages: {e}")
            return []
    
    def clear_session_history(self, session_id):
        """Clear all messages in a session"""
        try:
            session_ref = self.db.collection('sessions').document(session_id)
            session_ref.update({
                'messages': [],
                'last_accessed_at': firestore.SERVER_TIMESTAMP
            })
            return True
        except Exception as e:
            print(f"Error clearing session history: {e}")
            return False
    
    def delete_session(self, session_id, uid):
        """Delete a session"""
        try:
            # Delete session document
            session_ref = self.db.collection('sessions').document(session_id)
            session_ref.delete()
            
            # Remove session ID from user's session list
            user_ref = self.db.collection('users').document(uid)
            user_ref.update({
                'session_ids': firestore.ArrayRemove([session_id])
            })
            
            return True
        except Exception as e:
            print(f"Error deleting session: {e}")
            return False
    
    def update_session_access_time(self, session_id):
        """Update last accessed time for a session"""
        try:
            session_ref = self.db.collection('sessions').document(session_id)
            session_ref.update({
                'last_accessed_at': firestore.SERVER_TIMESTAMP
            })
            return True
        except Exception as e:
            print(f"Error updating session access time: {e}")
            return False
    
    # ============================================
    # STATISTICS
    # ============================================
    
    def get_user_stats(self, uid):
        """Get statistics for a user"""
        try:
            sessions = self.get_user_sessions(uid)
            total_messages = sum(len(s.get('messages', [])) for s in sessions)
            
            return {
                'total_sessions': len(sessions),
                'total_messages': total_messages,
                'avg_messages_per_session': total_messages / len(sessions) if sessions else 0
            }
        except Exception as e:
            print(f"Error getting user stats: {e}")
            return {
                'total_sessions': 0,
                'total_messages': 0,
                'avg_messages_per_session': 0
            }
