"""Domain blacklisting and email notification module."""
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import sys
from urllib.parse import urlparse
import tldextract

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config, ensure_dir

class BlacklistManager:
    """Manage blacklisted domains."""
    
    def __init__(self):
        self.config = load_config()
        db_path = Path(self.config['database']['path'])
        ensure_dir(db_path.parent)
        self.db_path = db_path
        self.table_name = self.config['database']['table_name']
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f'''
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT NOT NULL UNIQUE,
                url TEXT,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reason TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def extract_domain(self, url):
        """Extract domain from URL."""
        try:
            extracted = tldextract.extract(url)
            domain = f"{extracted.domain}.{extracted.suffix}"
            return domain
        except:
            try:
                parsed = urlparse(url if url.startswith('http') else f'http://{url}')
                return parsed.netloc or url
            except:
                return url
    
    def is_blacklisted(self, url):
        """Check if domain is blacklisted."""
        domain = self.extract_domain(url)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f'SELECT * FROM {self.table_name} WHERE domain = ?', (domain,))
        result = cursor.fetchone()
        
        conn.close()
        return result is not None
    
    def add_to_blacklist(self, url, reason="Phishing detected"):
        """Add domain to blacklist."""
        domain = self.extract_domain(url)
        
        if self.is_blacklisted(url):
            return False  # Already blacklisted
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                f'INSERT INTO {self.table_name} (domain, url, reason) VALUES (?, ?, ?)',
                (domain, url, reason)
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            conn.close()
            return False
    
    def get_blacklist(self, limit=100):
        """Get blacklisted domains."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f'SELECT * FROM {self.table_name} ORDER BY detected_at DESC LIMIT ?', (limit,))
        results = cursor.fetchall()
        
        conn.close()
        return results
    
    def remove_from_blacklist(self, domain):
        """Remove domain from blacklist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f'DELETE FROM {self.table_name} WHERE domain = ?', (domain,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted

class EmailNotifier:
    """Send email notifications."""
    
    def __init__(self):
        self.config = load_config()['email']
        self.enabled = self.config.get('enabled', True)
    
    def send_notification(self, url, domain, confidence):
        """Send email notification about detected phishing URL."""
        if not self.enabled:
            return False
        
        sender_email = self.config.get('sender_email', '')
        sender_password = self.config.get('sender_password', '')
        admin_email = self.config.get('admin_email', '')
        
        if not sender_email or not sender_password or not admin_email:
            print("Email configuration incomplete. Skipping email notification.")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = admin_email
            msg['Subject'] = f"Phishing URL Detected - {domain}"
            
            body = f"""
            Phishing URL Detected
            
            URL: {url}
            Domain: {domain}
            Confidence: {confidence:.2%}
            Detected At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            
            This domain has been automatically added to the blacklist.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
            if self.config.get('use_tls', True):
                server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending email notification: {e}")
            return False

class BlockingService:
    """Service for blocking phishing URLs."""
    
    def __init__(self):
        self.blacklist_manager = BlacklistManager()
        self.email_notifier = EmailNotifier()
    
    def block_url(self, url, confidence, reason="Phishing detected"):
        """Block a URL and send notification."""
        domain = self.blacklist_manager.extract_domain(url)
        
        # Add to blacklist
        added = self.blacklist_manager.add_to_blacklist(url, reason)
        
        if added:
            # Send email notification
            self.email_notifier.send_notification(url, domain, confidence)
            return True
        
        return False
    
    def is_blocked(self, url):
        """Check if URL is blocked."""
        return self.blacklist_manager.is_blacklisted(url)

