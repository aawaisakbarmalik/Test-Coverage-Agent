#!/usr/bin/env python3
"""
cli_agent.py
Minimal prototype: accept git/zip/local input, prepare workspace, print a handshake JSON.
"""
import argparse, uuid, json, os, tempfile, zipfile, sys
from datetime import datetime

def clone_git(url, branch=None):
    from git import Repo
    dest = tempfile.mkdtemp(prefix="repo_")
    Repo.clone_from(url, dest, branch=branch or "main", depth=1)
    return dest

def extract_zip(path):
    dest = tempfile.mkdtemp(prefix="repo_")
    with zipfile.ZipFile(path, 'r') as z:
        z.extractall(dest)
    return dest

def validate_local(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return os.path.abspath(path)

def build_handshake(sender="agent", recipient="supervisor", task_type="input_ingest", repo_path=None, input_type=None, source_spec=None):
    m = {
        "message_id": str(uuid.uuid4()),
        "version": "0.1",
        "sender": sender,
        "recipient": recipient,
        "type": "task_response",
        "related_message_id": None,
        "status": "success",
        "task": {
            "task_id": str(uuid.uuid4()),
            "task_type": task_type,
            "inputs": {
                "repo": {
                    "type": input_type,
                    "url_or_path": source_spec,
                    "resolved_path": repo_path
                }
            },
            "parameters": {}
        },
        "results": {
            "summary": {
                "resolved_path": repo_path,
                "detected_files_count": sum(len(files) for _,_,files in os.walk(repo_path)) if repo_path else 0
            }
        },
        "errors": None,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    return m

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--git", help="git repository URL to clone")
    p.add_argument("--zip", help="zip file path to extract")
    p.add_argument("--path", help="local repo path")
    p.add_argument("--branch", help="git branch (optional)")
    args = p.parse_args()

    try:
        if args.git:
            repo = clone_git(args.git, branch=args.branch)
            hs = build_handshake(repo_path=repo, input_type="git", source_spec=args.git)
        elif args.zip:
            repo = extract_zip(args.zip)
            hs = build_handshake(repo_path=repo, input_type="zip", source_spec=args.zip)
        elif args.path:
            repo = validate_local(args.path)
            hs = build_handshake(repo_path=repo, input_type="files", source_spec=args.path)
        else:
            p.print_help()
            sys.exit(1)
    except Exception as e:
        hs = {
            "message_id": str(uuid.uuid4()),
            "sender": "agent",
            "recipient": "supervisor",
            "type": "task_response",
            "status": "failed",
            "errors": str(e),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

    print(json.dumps(hs, indent=2))

if __name__ == "__main__":
    main()
