"""
Encryption utilities for secure storage of sensitive data
"""

from cryptography.fernet import Fernet
import hashlib
import base64
import os


class SecureStorage:
    """Handle encryption/decryption of sensitive data."""
    
    def __init__(self):
        """Initialize encryption with a derived key."""
        # Generate encryption key from bot token (must be consistent)
        bot_token = os.getenv("BOT_TOKEN", "")
        
        if not bot_token:
            raise ValueError("BOT_TOKEN must be set for encryption")
        
        # Derive a stable encryption key from bot token
        # Use SHA256 hash to create a 32-byte key, then base64 encode for Fernet
        key_material = hashlib.sha256(bot_token.encode()).digest()
        self.key = base64.urlsafe_b64encode(key_material)
        self.cipher = Fernet(self.key)
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a string and return base64-encoded ciphertext.
        
        Args:
            plaintext: The string to encrypt
            
        Returns:
            Base64-encoded encrypted string
        """
        if not plaintext:
            return ""
        
        encrypted = self.cipher.encrypt(plaintext.encode())
        return base64.b64encode(encrypted).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """
        Decrypt a base64-encoded ciphertext.
        
        Args:
            ciphertext: Base64-encoded encrypted string
            
        Returns:
            Decrypted plaintext string
        """
        if not ciphertext:
            return ""
        
        try:
            encrypted = base64.b64decode(ciphertext.encode())
            decrypted = self.cipher.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"Failed to decrypt data: {e}")
    
    def is_encrypted(self, data: str) -> bool:
        """
        Check if a string appears to be encrypted.
        
        Args:
            data: String to check
            
        Returns:
            True if data appears encrypted, False otherwise
        """
        try:
            # Try to decode as base64
            base64.b64decode(data.encode())
            # Check if it has the Fernet token structure (starts with 'g' in base64)
            return len(data) > 40 and '=' in data[-5:]
        except:
            return False
