"""
bad_code.py
Sample Python file containing multiple anti-patterns for demo purposes.
Used to test the code review assistant.
"""

import os
import sqlite3

# AP005: Hardcoded credentials
API_KEY = "sk-abc123secretkey"
DB_PASSWORD = "admin123"


# AP002: Mutable default argument
def get_users(db_path, cache=[]):
    if cache:
        return cache

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # AP003: SQL injection vulnerability
    user_input = input("Enter username filter: ")
    cursor.execute("SELECT * FROM users WHERE name = '%s'" % user_input)
    results = cursor.fetchall()

    cache.extend(results)
    return results


# AP004: Global variable mutation
counter = 0

def increment():
    global counter
    counter += 1
    return counter


# AP001: Bare except
def parse_config(filepath):
    try:
        with open(filepath) as f:
            return eval(f.read())    # Also: dangerous use of eval()
    except:
        return {}


# AP007: O(n²) nested loop
def find_duplicates(items):
    duplicates = []
    for i in range(len(items)):
        for j in range(len(items)):   # Same collection!
            if i != j and items[i] == items[j]:
                if items[i] not in duplicates:
                    duplicates.append(items[i])
    return duplicates


# AP006: Shadowing built-in
list = [1, 2, 3]
id = "user_007"


# AP008: Missing type hints
def process_data(data, threshold, normalize):
    if normalize:
        data = [x / max(data) for x in data]
    return [x for x in data if x > threshold]
