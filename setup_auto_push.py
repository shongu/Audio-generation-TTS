#!/usr/bin/env python3
"""
Setup script to configure automatic pushing to GitHub
"""

import os
import subprocess
import shutil

def setup_auto_push():
    """Set up automatic pushing configuration"""
    print("🔧 Setting up auto-push configuration...")
    
    # Check if we're in a git repository
    if not os.path.exists('.git'):
        print("❌ Not in a git repository!")
        return False
    
    # Create post-commit hook
    hook_content = '''#!/bin/sh
# Auto-push hook - pushes to GitHub after each commit
echo "🚀 Auto-pushing to GitHub..."
git push origin master
if [ $? -eq 0 ]; then
    echo "✅ Successfully pushed to GitHub!"
else
    echo "❌ Failed to push to GitHub"
fi
'''
    
    # Write the hook (Windows version)
    hook_path = '.git/hooks/post-commit'
    try:
        with open(hook_path, 'w') as f:
            f.write(hook_content)
        
        # Make it executable (on Unix-like systems)
        if os.name != 'nt':  # Not Windows
            os.chmod(hook_path, 0o755)
        
        print("✅ Post-commit hook created successfully!")
        print("📝 Now every commit will automatically push to GitHub")
        return True
        
    except Exception as e:
        print(f"❌ Error creating hook: {str(e)}")
        return False

def create_manual_push_script():
    """Create a manual push script for when you want to push manually"""
    script_content = '''@echo off
echo 🚀 Manual push to GitHub...
git add .
git commit -m "Manual commit: %date% %time%"
git push origin master
echo ✅ Push completed!
pause
'''
    
    try:
        with open('manual_push.bat', 'w') as f:
            f.write(script_content)
        print("✅ Manual push script created: manual_push.bat")
        return True
    except Exception as e:
        print(f"❌ Error creating manual script: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔧 CoquiTTS Auto-Push Setup")
    print("=" * 40)
    
    # Setup automatic pushing
    if setup_auto_push():
        print("\n✅ Auto-push setup completed!")
        print("📋 What happens now:")
        print("   • Every time you commit, it will automatically push to GitHub")
        print("   • You can also use auto_push.bat for manual pushes")
        print("   • Use manual_push.bat for manual commits and pushes")
    else:
        print("\n❌ Auto-push setup failed!")
    
    # Create manual push script
    create_manual_push_script()
    
    print("\n🎉 Setup complete! Your changes will now be automatically pushed to GitHub.")
