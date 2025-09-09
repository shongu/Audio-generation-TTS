#!/usr/bin/env python3
"""
Auto-push script for CoquiTTS project
Automatically commits and pushes changes to GitHub
"""

import subprocess
import sys
import os
from datetime import datetime

def run_command(command, description=""):
    """Run a git command and return the result"""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, cwd=os.getcwd())
        if result.returncode == 0:
            print(f"✅ {description}: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ {description} failed: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"❌ Error running {description}: {str(e)}")
        return False

def auto_push():
    """Automatically add, commit, and push changes"""
    print("🚀 Starting auto-push process...")
    
    # Check if we're in a git repository
    if not os.path.exists('.git'):
        print("❌ Not in a git repository!")
        return False
    
    # Check git status
    status_result = subprocess.run('git status --porcelain', shell=True, capture_output=True, text=True)
    if not status_result.stdout.strip():
        print("📝 No changes to commit")
        return True
    
    # Add all changes
    if not run_command('git add .', "Adding changes"):
        return False
    
    # Create commit message with timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    commit_message = f"Auto-commit: {timestamp}"
    
    # Commit changes
    if not run_command(f'git commit -m "{commit_message}"', "Committing changes"):
        return False
    
    # Push to GitHub
    if not run_command('git push origin master', "Pushing to GitHub"):
        return False
    
    print("🎉 Auto-push completed successfully!")
    return True

if __name__ == "__main__":
    auto_push()
