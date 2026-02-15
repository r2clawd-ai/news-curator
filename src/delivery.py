#!/usr/bin/env python3
"""
Delivery Service for News Curator
Sends briefings via iMessage, Email, or saves HTML
"""

import os
import subprocess
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

class DeliveryService:
    """Delivers briefings via various channels"""
    
    def __init__(self):
        self.temp_dir = Path("/tmp")
        
    def to_pdf(self, html_content: str, output_name: str = "briefing") -> Optional[Path]:
        """Convert HTML to PDF using webkit"""
        output_path = self.temp_dir / f"{output_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        try:
            # Try using wkhtmltopdf if available
            result = subprocess.run(
                ["wkhtmltopdf", "-q", "--enable-local-file-access", "-", str(output_path)],
                input=html_content.encode(),
                capture_output=True
            )
            if result.returncode == 0 and output_path.exists():
                print(f"✓ PDF saved: {output_path}")
                return output_path
        except FileNotFoundError:
            pass
        
        # Fallback: just save HTML
        html_path = output_path.with_suffix(".html")
        with open(html_path, 'w') as f:
            f.write(html_content)
        print(f"✓ HTML saved (PDF not available): {html_path}")
        return None
    
    def send_imessage(self, phone: str, message: str, attachment_path: Optional[Path] = None) -> bool:
        """Send via iMessage using imsg CLI"""
        
        try:
            # Build command
            cmd = ["imsg", "send", "--to", phone, "--service", "imessage"]
            
            if message:
                cmd.extend(["--text", message])
            
            if attachment_path and attachment_path.exists():
                cmd.extend(["--file", str(attachment_path)])
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 or result.stdout.strip() == "sent":
                print(f"✓ Sent to {phone}")
                return True
            else:
                print(f"⚠️ imsg output: {result.stdout} {result.stderr}")
                return False
                
        except Exception as e:
            print(f"⚠️ iMessage error: {e}")
            return False
    
    def send_email(self, to: str, subject: str, html_content: str, attachment_path: Optional[Path] = None) -> bool:
        """Send via email with HTML body"""
        
        # Convert HTML to plain text
        import re
        text_content = re.sub('<[^<]+?>', '', html_content)
        text_content = text_content[:500] + "..." if len(text_content) > 500 else text_content
        
        try:
            # Use osascript for Apple Mail
            script = f'''
tell application "Mail"
    set theMessage to make new outgoing message with properties {{subject:"{subject}", content:"{text_content}" & return & return & "- R2 🤖"}}
    tell theMessage
        set visible to false
        make new to recipient at end of to recipients with properties {{address:"{to}"}}
'''
            if attachment_path and attachment_path.exists():
                script += f'''
        make new attachment with properties {{file name:"{attachment_path}" as POSIX file}} at after the last paragraph
'''
            
            script += "    end tell\nend tell"
            
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print(f"✓ Emailed to {to}")
                return True
            else:
                print(f"⚠️ Email failed: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"⚠️ Email error: {e}")
            return False
    
    def deliver(self, phone: str, email: str, html_content: str, 
                delivery_method: str = "imessage") -> bool:
        """Deliver briefing via specified method"""
        
        # Generate PDF (or HTML fallback)
        pdf_path = self.to_pdf(html_content)
        
        message = f"📰 Your daily briefing - {datetime.now().strftime('%B %d')}"
        
        if delivery_method in ["imessage", "both"]:
            success = self.send_imessage(phone, message, pdf_path)
            if not success:
                # Fallback to email
                self.send_email(email, "Your Daily Briefing", html_content, pdf_path)
        
        if delivery_method in ["email", "both"]:
            self.send_email(email, "Your Daily Briefing", html_content, pdf_path)
        
        return True

def main():
    """Test delivery"""
    delivery = DeliveryService()
    
    # Load test HTML
    from pathlib import Path
    html_path = Path(__file__).parent.parent / "data" / "briefing_latest.html"
    
    if html_path.exists():
        with open(html_path) as f:
            html = f.read()
        
        # Test PDF
        pdf = delivery.to_pdf(html)
        print(f"Output: {pdf}")
    else:
        print("No HTML to test")

if __name__ == "__main__":
    main()
