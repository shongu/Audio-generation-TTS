#!/usr/bin/env python3
"""
AI Assistant Auto-Push Function
This is the main function that the AI assistant will call whenever it makes changes
"""

import subprocess
import os
from datetime import datetime

def ai_push_changes():
    """
    AI Assistant function to automatically push changes to GitHub
    This function is called by the AI assistant whenever code changes are made
    """
    print("🤖 AI Assistant: Automatically pushing changes to GitHub...")
    
    try:
        # Check if we're in a git repository
        if not os.path.exists('.git'):
            print("❌ Not in a git repository!")
            return False
        
        # Check if there are any changes
        status_result = subprocess.run('git status --porcelain', shell=True, capture_output=True, text=True)
        if not status_result.stdout.strip():
            print("📝 No changes to commit")
            return True
        
        # Add all changes
        print("📁 Adding all changes...")
        add_result = subprocess.run('git add .', shell=True, capture_output=True, text=True)
        if add_result.returncode != 0:
            print(f"❌ Failed to add changes: {add_result.stderr}")
            return False
        
        # Create commit message
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        commit_message = f"AI Assistant: Auto-commit {timestamp}"
        
        # Commit changes
        print("💾 Committing changes...")
        commit_result = subprocess.run(f'git commit -m "{commit_message}"', shell=True, capture_output=True, text=True)
        if commit_result.returncode != 0:
            print(f"❌ Failed to commit: {commit_result.stderr}")
            return False
        
        # Push to GitHub
        print("🚀 Pushing to GitHub...")
        push_result = subprocess.run('git push origin master', shell=True, capture_output=True, text=True)
        if push_result.returncode != 0:
            print(f"❌ Failed to push: {push_result.stderr}")
            return False
        
        print("✅ Successfully pushed changes to GitHub!")
        print(f"📝 Commit message: {commit_message}")
        return True
        
    except Exception as e:
        print(f"❌ Error during auto-push: {str(e)}")
        return False

if __name__ == "__main__":
    ai_push_changes()
