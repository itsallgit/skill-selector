#!/usr/bin/env python3
"""
Generate test user JSON files with realistic skill distributions.

This script generates individual user skill selection files with:
- Unique email addresses in format: test-###@email.com
- Valid skill IDs from skills-master.json
- Realistic skill distributions based on experience levels
- Varied ratings (1-3) appropriate to user experience

Usage with pyenv:
    # Ensure you have Python 3.8+ installed
    pyenv install 3.11.0  # or your preferred version
    pyenv local 3.11.0
    
    # Run the script
    python generate-test-users.py <number_of_users>

Example:
    python generate-test-users.py 50

Requirements:
    No external dependencies required
"""

import json
import os
import sys
import random
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Tuple


# Constants
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
SKILLS_MASTER_PATH = PROJECT_ROOT / "data" / "skills-master.json"
USERS_OUTPUT_DIR = PROJECT_ROOT / "data" / "users"

# Experience level profiles
EXPERIENCE_PROFILES = {
    "junior": {
        "weight": 0.25,  # 25% of users
        "skill_count_range": (2, 5),
        "rating_distribution": [0.6, 0.35, 0.05],  # 60% rating 1, 35% rating 2, 5% rating 3
        "multi_l1_probability": 0.1,  # 10% chance of skills across multiple L1s
        "l4_selection_range": (0.0, 0.5),  # Select 0-50% of available L4 skills
    },
    "mid": {
        "weight": 0.45,  # 45% of users
        "skill_count_range": (4, 10),
        "rating_distribution": [0.25, 0.50, 0.25],  # Balanced distribution
        "multi_l1_probability": 0.2,  # 20% chance
        "l4_selection_range": (0.2, 0.7),  # Select 20-70% of available L4 skills
    },
    "senior": {
        "weight": 0.30,  # 30% of users
        "skill_count_range": (3, 15),
        "rating_distribution": [0.10, 0.40, 0.50],  # 50% rating 3, 40% rating 2
        "multi_l1_probability": 0.25,  # 25% chance
        "l4_selection_range": (0.3, 1.0),  # Select 30-100% of available L4 skills
    }
}


class SkillHierarchy:
    """Parse and manage the skills hierarchy from skills-master.json"""
    
    def __init__(self, skills_data: List[Dict[str, Any]]):
        self.skills_data = skills_data
        self.l1_skills = []
        self.hierarchy = {}
        self._build_hierarchy()
    
    def _build_hierarchy(self):
        """Build a navigable hierarchy structure"""
        for l1 in self.skills_data:
            l1_id = l1["id"]
            self.l1_skills.append(l1_id)
            self.hierarchy[l1_id] = {
                "title": l1["title"],
                "l2": {}
            }
            
            for l2 in l1.get("skills", []):
                l2_id = l2["id"]
                self.hierarchy[l1_id]["l2"][l2_id] = {
                    "title": l2["title"],
                    "l3": {}
                }
                
                for l3 in l2.get("skills", []):
                    l3_id = l3["id"]
                    l4_skills = []
                    
                    # Extract L4 skills if they exist
                    for l4 in l3.get("skills", []):
                        if l4.get("level") == 4:
                            l4_skills.append(l4["id"])
                    
                    self.hierarchy[l1_id]["l2"][l2_id]["l3"][l3_id] = {
                        "title": l3["title"],
                        "l4": l4_skills
                    }
    
    def get_random_l3_skill(self, l1_id: str, l2_id: str = None) -> Tuple[str, str, str, List[str]]:
        """
        Get a random L3 skill (and its available L4 skills) from the hierarchy.
        Returns: (l1_id, l2_id, l3_id, available_l4_ids)
        """
        if l2_id is None:
            # Select random L2 within the L1
            l2_ids = list(self.hierarchy[l1_id]["l2"].keys())
            l2_id = random.choice(l2_ids)
        
        # Select random L3 within the L2
        l3_ids = list(self.hierarchy[l1_id]["l2"][l2_id]["l3"].keys())
        l3_id = random.choice(l3_ids)
        
        # Get available L4 skills
        l4_skills = self.hierarchy[l1_id]["l2"][l2_id]["l3"][l3_id]["l4"]
        
        return l1_id, l2_id, l3_id, l4_skills
    
    def get_all_l3_in_l2(self, l1_id: str, l2_id: str) -> List[Tuple[str, str, str, List[str]]]:
        """Get all L3 skills within an L2 category"""
        l3_skills = []
        for l3_id, l3_data in self.hierarchy[l1_id]["l2"][l2_id]["l3"].items():
            l3_skills.append((l1_id, l2_id, l3_id, l3_data["l4"]))
        return l3_skills


class UserGenerator:
    """Generate realistic user profiles with skills"""
    
    def __init__(self, skill_hierarchy: SkillHierarchy):
        self.skill_hierarchy = skill_hierarchy
        self.next_user_number = self._get_next_user_number()
    
    def _get_next_user_number(self) -> int:
        """Find the highest existing test user number and return the next number"""
        max_number = 0
        
        if USERS_OUTPUT_DIR.exists():
            # Pattern to match test-###@email.com.json files
            pattern = re.compile(r'test-(\d+)@email\.com\.json')
            
            for file in USERS_OUTPUT_DIR.glob("test-*.json"):
                match = pattern.match(file.name)
                if match:
                    number = int(match.group(1))
                    max_number = max(max_number, number)
        
        return max_number + 1
    
    def _generate_unique_email(self) -> str:
        """Generate a unique email address in format test-###@email.com"""
        email = f"test-{self.next_user_number:03d}@email.com"
        self.next_user_number += 1
        return email
    
    def _select_experience_profile(self) -> str:
        """Randomly select an experience level based on weights"""
        profiles = list(EXPERIENCE_PROFILES.keys())
        weights = [EXPERIENCE_PROFILES[p]["weight"] for p in profiles]
        return random.choices(profiles, weights=weights)[0]
    
    def _get_rating_for_profile(self, profile_name: str) -> int:
        """Generate a rating appropriate for the experience profile"""
        distribution = EXPERIENCE_PROFILES[profile_name]["rating_distribution"]
        rating = random.choices([1, 2, 3], weights=distribution)[0]
        return rating
    
    def _select_l4_subset(self, available_l4s: List[str], profile_name: str) -> List[str]:
        """Select a subset of L4 skills based on experience profile"""
        if not available_l4s:
            return []
        
        min_ratio, max_ratio = EXPERIENCE_PROFILES[profile_name]["l4_selection_range"]
        
        # Determine how many L4s to select
        num_available = len(available_l4s)
        min_count = max(0, int(num_available * min_ratio))
        max_count = max(min_count, int(num_available * max_ratio))
        
        # Random count within range
        count = random.randint(min_count, max_count)
        
        # Randomly select L4 skills
        return random.sample(available_l4s, count) if count > 0 else []
    
    def _generate_focused_skills(self, profile_name: str, target_count: int) -> List[Dict[str, Any]]:
        """Generate skills focused on one L1 category"""
        selected_skills = []
        
        # Select a random L1 category
        l1_id = random.choice(self.skill_hierarchy.l1_skills)
        
        # Sometimes cluster within a specific L2
        cluster_in_l2 = random.random() < 0.4  # 40% chance to cluster
        
        if cluster_in_l2:
            # Pick a random L2 and select multiple L3s from it
            l2_ids = list(self.skill_hierarchy.hierarchy[l1_id]["l2"].keys())
            l2_id = random.choice(l2_ids)
            
            available_l3s = self.skill_hierarchy.get_all_l3_in_l2(l1_id, l2_id)
            
            # Select multiple L3s from this L2
            num_to_select = min(len(available_l3s), target_count)
            selected_l3s = random.sample(available_l3s, num_to_select)
            
            for l1, l2, l3, l4s in selected_l3s:
                selected_l4s = self._select_l4_subset(l4s, profile_name)
                rating = self._get_rating_for_profile(profile_name)
                
                selected_skills.append({
                    "l1Id": l1,
                    "l2Id": l2,
                    "l3Id": l3,
                    "l4Ids": selected_l4s,
                    "rating": rating
                })
        else:
            # Select L3s from random L2s within the L1
            max_attempts = target_count * 10  # Prevent infinite loops
            attempts = 0
            
            while len(selected_skills) < target_count and attempts < max_attempts:
                attempts += 1
                l1, l2, l3, l4s = self.skill_hierarchy.get_random_l3_skill(l1_id)
                
                # Avoid duplicate L3 skills
                if any(skill["l3Id"] == l3 for skill in selected_skills):
                    continue
                
                selected_l4s = self._select_l4_subset(l4s, profile_name)
                rating = self._get_rating_for_profile(profile_name)
                
                selected_skills.append({
                    "l1Id": l1,
                    "l2Id": l2,
                    "l3Id": l3,
                    "l4Ids": selected_l4s,
                    "rating": rating
                })
        
        return selected_skills
    
    def _generate_diverse_skills(self, profile_name: str, target_count: int) -> List[Dict[str, Any]]:
        """Generate skills across multiple L1 categories"""
        selected_skills = []
        
        # Select 2-3 different L1 categories
        num_l1s = random.randint(2, min(3, len(self.skill_hierarchy.l1_skills)))
        selected_l1s = random.sample(self.skill_hierarchy.l1_skills, num_l1s)
        
        # Distribute skill count across L1s
        skills_per_l1 = [target_count // num_l1s] * num_l1s
        # Add remainder to random L1s
        for i in range(target_count % num_l1s):
            skills_per_l1[random.randint(0, num_l1s - 1)] += 1
        
        max_attempts = target_count * 10  # Prevent infinite loops
        
        for l1_id, count in zip(selected_l1s, skills_per_l1):
            attempts = 0
            added = 0
            
            while added < count and attempts < max_attempts:
                attempts += 1
                l1, l2, l3, l4s = self.skill_hierarchy.get_random_l3_skill(l1_id)
                
                # Avoid duplicate L3 skills
                if any(skill["l3Id"] == l3 for skill in selected_skills):
                    continue
                
                selected_l4s = self._select_l4_subset(l4s, profile_name)
                rating = self._get_rating_for_profile(profile_name)
                
                selected_skills.append({
                    "l1Id": l1,
                    "l2Id": l2,
                    "l3Id": l3,
                    "l4Ids": selected_l4s,
                    "rating": rating
                })
                added += 1
        
        return selected_skills
    
    def generate_user(self) -> Dict[str, Any]:
        """Generate a complete user profile"""
        # Select experience profile
        profile_name = self._select_experience_profile()
        profile = EXPERIENCE_PROFILES[profile_name]
        
        # Determine number of skills
        min_skills, max_skills = profile["skill_count_range"]
        target_skill_count = random.randint(min_skills, max_skills)
        
        # Decide if skills should be focused or diverse
        is_diverse = random.random() < profile["multi_l1_probability"]
        
        # Generate skills
        if is_diverse:
            selected_skills = self._generate_diverse_skills(profile_name, target_skill_count)
        else:
            selected_skills = self._generate_focused_skills(profile_name, target_skill_count)
        
        # Generate unique email
        email = self._generate_unique_email()
        
        # Create user object
        user_data = {
            "userEmail": email,
            "selectedSkills": selected_skills,
            "lastUpdated": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        
        return user_data
    
    def save_user(self, user_data: Dict[str, Any]) -> str:
        """Save user data to JSON file"""
        # Ensure output directory exists
        USERS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Create filename from email
        email = user_data["userEmail"]
        filepath = USERS_OUTPUT_DIR / f"{email}.json"
        
        # Write JSON file
        with open(filepath, 'w') as f:
            json.dump(user_data, f, indent=4)
        
        return str(filepath)


def load_skills_master() -> List[Dict[str, Any]]:
    """Load the skills master data"""
    if not SKILLS_MASTER_PATH.exists():
        print(f"Error: skills-master.json not found at {SKILLS_MASTER_PATH}")
        sys.exit(1)
    
    with open(SKILLS_MASTER_PATH, 'r') as f:
        return json.load(f)


def main():
    """Main entry point"""
    if len(sys.argv) != 2:
        print("Usage: python generate-test-users.py <number_of_users>")
        print("Example: python generate-test-users.py 50")
        sys.exit(1)
    
    try:
        num_users = int(sys.argv[1])
        if num_users <= 0:
            raise ValueError("Number of users must be positive")
    except ValueError as e:
        print(f"Error: Invalid number of users. {e}")
        sys.exit(1)
    
    print(f"Generating {num_users} test users...")
    print(f"Skills master: {SKILLS_MASTER_PATH}")
    print(f"Output directory: {USERS_OUTPUT_DIR}")
    print()
    
    # Load skills hierarchy
    skills_data = load_skills_master()
    skill_hierarchy = SkillHierarchy(skills_data)
    
    print(f"Loaded skills hierarchy:")
    print(f"  - {len(skill_hierarchy.l1_skills)} Level 1 categories")
    total_l3 = sum(
        len(l2_data["l3"]) 
        for l1_data in skill_hierarchy.hierarchy.values() 
        for l2_data in l1_data["l2"].values()
    )
    print(f"  - {total_l3} Level 3 skills available")
    print()
    
    # Generate users
    generator = UserGenerator(skill_hierarchy)
    
    generated_files = []
    for i in range(num_users):
        user_data = generator.generate_user()
        filepath = generator.save_user(user_data)
        generated_files.append(filepath)
        
        # Print progress
        email = user_data["userEmail"]
        skill_count = len(user_data["selectedSkills"])
        print(f"  [{i+1}/{num_users}] Generated: {email} ({skill_count} skills)")
    
    print()
    print(f"✓ Successfully generated {num_users} user files in {USERS_OUTPUT_DIR}")
    print()
    
    # Summary statistics
    print("Generation Summary:")
    junior_count = int(num_users * EXPERIENCE_PROFILES["junior"]["weight"])
    mid_count = int(num_users * EXPERIENCE_PROFILES["mid"]["weight"])
    senior_count = num_users - junior_count - mid_count
    print(f"  - ~{junior_count} junior users (2-5 skills, mostly rating 1-2)")
    print(f"  - ~{mid_count} mid-level users (4-10 skills, balanced ratings)")
    print(f"  - ~{senior_count} senior users (3-15 skills, mostly rating 2-3)")


if __name__ == "__main__":
    main()
