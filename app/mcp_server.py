"""
EduPath MCP Server — stdio transport
Exposes 5 educational tools to SkillAssessorAgent, LearningPlannerAgent,
and ResourceCuratorAgent via MCPToolset.
"""

import json
import random
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("edupath-mcp-server")


# ─────────────────────────────────────────────────────────────────────────────
# Tool 1: search_free_courses
# Used by: LearningPlannerAgent
# Returns free course recommendations for a subject and grade level
# ─────────────────────────────────────────────────────────────────────────────
@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_free_courses",
            description=(
                "Search for free, accessible online courses for a given subject and grade level. "
                "Returns course titles, platforms, URLs, and offline availability."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Subject to search (e.g., 'mathematics', 'science', 'english')",
                    },
                    "grade": {
                        "type": "string",
                        "description": "Student's grade level (e.g., '5', '8', '10')",
                    },
                    "skill_level": {
                        "type": "string",
                        "enum": ["BEGINNER", "INTERMEDIATE", "ADVANCED"],
                        "description": "Student's current skill level",
                    },
                },
                "required": ["subject", "grade"],
            },
        ),
        Tool(
            name="fetch_topic_resources",
            description=(
                "Fetch specific free resources (videos, articles, worksheets) for a given topic. "
                "Prioritizes Khan Academy, open textbooks, and government education portals."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "Specific topic to fetch resources for (e.g., 'fractions', 'photosynthesis')",
                    },
                    "resource_type": {
                        "type": "string",
                        "enum": ["video", "article", "exercise", "book", "all"],
                        "description": "Type of resource to fetch",
                        "default": "all",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return",
                        "default": 5,
                    },
                },
                "required": ["topic"],
            },
        ),
        Tool(
            name="get_quiz_questions",
            description=(
                "Get age-appropriate quiz questions for skill assessment in a given subject. "
                "Returns multiple-choice questions to evaluate student knowledge level."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Subject for the quiz (e.g., 'mathematics', 'english')",
                    },
                    "grade": {
                        "type": "string",
                        "description": "Target grade level",
                    },
                    "num_questions": {
                        "type": "integer",
                        "description": "Number of questions to return (default: 5)",
                        "default": 5,
                    },
                },
                "required": ["subject", "grade"],
            },
        ),
        Tool(
            name="track_progress",
            description=(
                "Initialize or update a student's progress tracker. "
                "Returns a tracker ID for monitoring learning milestones."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["initialize", "update", "get_status"],
                        "description": "Action to perform on the tracker",
                    },
                    "student_id": {
                        "type": "string",
                        "description": "Anonymized student identifier",
                    },
                    "milestone": {
                        "type": "string",
                        "description": "Milestone achieved (for 'update' action)",
                    },
                },
                "required": ["action", "student_id"],
            },
        ),
        Tool(
            name="get_learning_standards",
            description=(
                "Retrieve national/state curriculum learning standards for a subject and grade. "
                "Ensures the learning plan aligns with official educational benchmarks."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "subject": {
                        "type": "string",
                        "description": "Subject area (e.g., 'mathematics', 'science')",
                    },
                    "grade": {
                        "type": "string",
                        "description": "Grade level",
                    },
                    "country": {
                        "type": "string",
                        "description": "Country code for standards (default: 'IN' for India)",
                        "default": "IN",
                    },
                },
                "required": ["subject", "grade"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:

    # ── Tool 1: search_free_courses ────────────────────────────────────────
    if name == "search_free_courses":
        subject = arguments.get("subject", "general")
        grade = arguments.get("grade", "5")
        skill_level = arguments.get("skill_level", "BEGINNER")

        courses = {
            "mathematics": [
                {"title": "Khan Academy Math", "platform": "Khan Academy", "url": "https://khanacademy.org/math", "offline": False},
                {"title": "NCERT Mathematics Textbooks", "platform": "NCERT", "url": "https://ncert.nic.in/textbook.php", "offline": True},
                {"title": "Desmos Math Tools", "platform": "Desmos", "url": "https://desmos.com", "offline": False},
                {"title": "Math Antics (YouTube)", "platform": "YouTube", "url": "https://youtube.com/@mathantics", "offline": False},
            ],
            "science": [
                {"title": "Khan Academy Science", "platform": "Khan Academy", "url": "https://khanacademy.org/science", "offline": False},
                {"title": "NCERT Science Books", "platform": "NCERT", "url": "https://ncert.nic.in/textbook.php", "offline": True},
                {"title": "CK-12 Science", "platform": "CK-12", "url": "https://ck12.org", "offline": True},
                {"title": "NASA STEM Resources", "platform": "NASA", "url": "https://stem.nasa.gov", "offline": False},
            ],
            "english": [
                {"title": "British Council LearnEnglish", "platform": "British Council", "url": "https://learnenglish.britishcouncil.org", "offline": False},
                {"title": "Khan Academy English", "platform": "Khan Academy", "url": "https://khanacademy.org/ela", "offline": False},
                {"title": "NCERT English Textbooks", "platform": "NCERT", "url": "https://ncert.nic.in/textbook.php", "offline": True},
                {"title": "CommonLit Reading", "platform": "CommonLit", "url": "https://commonlit.org", "offline": False},
            ],
        }

        result = courses.get(subject.lower(), [
            {"title": f"Khan Academy {subject.title()}", "platform": "Khan Academy", "url": f"https://khanacademy.org", "offline": False},
            {"title": f"NCERT {subject.title()} Textbooks", "platform": "NCERT", "url": "https://ncert.nic.in", "offline": True},
        ])

        return [TextContent(
            type="text",
            text=json.dumps({
                "subject": subject,
                "grade": grade,
                "skill_level": skill_level,
                "courses": result,
                "total_found": len(result),
            }, indent=2)
        )]

    # ── Tool 2: fetch_topic_resources ──────────────────────────────────────
    elif name == "fetch_topic_resources":
        topic = arguments.get("topic", "")
        resource_type = arguments.get("resource_type", "all")
        max_results = arguments.get("max_results", 5)

        # Simulated resource database
        resources = [
            {
                "title": f"Introduction to {topic.title()} — Khan Academy",
                "url": f"https://khanacademy.org/search?referer=%2F&page_search_query={topic.replace(' ', '+')}",
                "type": "video",
                "duration_mins": 15,
                "offline_available": False,
                "quality_score": 0.95,
            },
            {
                "title": f"{topic.title()} — NCERT Chapter",
                "url": "https://ncert.nic.in/textbook.php",
                "type": "book",
                "duration_mins": 45,
                "offline_available": True,
                "quality_score": 0.90,
            },
            {
                "title": f"Practice Exercises: {topic.title()} — CK-12",
                "url": f"https://ck12.org/search/?q={topic.replace(' ', '+')}",
                "type": "exercise",
                "duration_mins": 20,
                "offline_available": True,
                "quality_score": 0.88,
            },
            {
                "title": f"{topic.title()} Explained Simply — YouTube",
                "url": f"https://youtube.com/results?search_query={topic.replace(' ', '+')}+for+students",
                "type": "video",
                "duration_mins": 12,
                "offline_available": False,
                "quality_score": 0.82,
            },
            {
                "title": f"{topic.title()} Study Guide — OpenStax",
                "url": f"https://openstax.org",
                "type": "article",
                "duration_mins": 30,
                "offline_available": True,
                "quality_score": 0.87,
            },
        ]

        if resource_type != "all":
            resources = [r for r in resources if r["type"] == resource_type]

        return [TextContent(
            type="text",
            text=json.dumps({
                "topic": topic,
                "resource_type": resource_type,
                "resources": resources[:max_results],
            }, indent=2)
        )]

    # ── Tool 3: get_quiz_questions ─────────────────────────────────────────
    elif name == "get_quiz_questions":
        subject = arguments.get("subject", "mathematics")
        grade = arguments.get("grade", "5")
        num_questions = arguments.get("num_questions", 5)

        quiz_bank = {
            "mathematics": [
                {"q": "What is 15 × 8?", "options": ["110", "120", "130", "115"], "answer": "120"},
                {"q": "What is the area of a rectangle with length 6 and width 4?", "options": ["10", "20", "24", "22"], "answer": "24"},
                {"q": "Solve: 3x + 5 = 20. What is x?", "options": ["4", "5", "6", "7"], "answer": "5"},
                {"q": "What is 25% of 200?", "options": ["25", "50", "75", "100"], "answer": "50"},
                {"q": "What is the next prime number after 7?", "options": ["8", "9", "10", "11"], "answer": "11"},
            ],
            "science": [
                {"q": "What gas do plants absorb during photosynthesis?", "options": ["Oxygen", "Carbon Dioxide", "Nitrogen", "Hydrogen"], "answer": "Carbon Dioxide"},
                {"q": "What is the unit of force?", "options": ["Watt", "Joule", "Newton", "Pascal"], "answer": "Newton"},
                {"q": "How many chambers does a human heart have?", "options": ["2", "3", "4", "6"], "answer": "4"},
                {"q": "What planet is closest to the Sun?", "options": ["Venus", "Earth", "Mars", "Mercury"], "answer": "Mercury"},
                {"q": "What is the chemical symbol for water?", "options": ["WA", "H2O", "HO2", "W2O"], "answer": "H2O"},
            ],
            "english": [
                {"q": "Which word is a synonym for 'happy'?", "options": ["Sad", "Joyful", "Angry", "Tired"], "answer": "Joyful"},
                {"q": "What is the past tense of 'run'?", "options": ["Runned", "Running", "Ran", "Runs"], "answer": "Ran"},
                {"q": "Which sentence is grammatically correct?", "options": ["She go to school.", "She goes to school.", "She going to school.", "She gone to school."], "answer": "She goes to school."},
                {"q": "What is a noun?", "options": ["An action word", "A describing word", "A person, place, or thing", "A connecting word"], "answer": "A person, place, or thing"},
                {"q": "What does the prefix 'un-' mean?", "options": ["Again", "Before", "Not/opposite", "After"], "answer": "Not/opposite"},
            ],
        }

        questions = quiz_bank.get(subject.lower(), quiz_bank["mathematics"])
        selected = random.sample(questions, min(num_questions, len(questions)))

        return [TextContent(
            type="text",
            text=json.dumps({
                "subject": subject,
                "grade": grade,
                "questions": selected,
                "instructions": "These questions help assess the student's current knowledge level.",
            }, indent=2)
        )]

    # ── Tool 4: track_progress ─────────────────────────────────────────────
    elif name == "track_progress":
        action = arguments.get("action", "initialize")
        student_id = arguments.get("student_id", "anonymous")
        milestone = arguments.get("milestone", "")

        tracker_id = f"EDUPATH-{student_id[:8].upper()}-{random.randint(1000, 9999)}"

        if action == "initialize":
            return [TextContent(
                type="text",
                text=json.dumps({
                    "tracker_id": tracker_id,
                    "student_id": student_id,
                    "status": "initialized",
                    "milestones_completed": [],
                    "current_week": 1,
                    "message": "Progress tracker initialized. Student is ready to begin Week 1.",
                }, indent=2)
            )]
        elif action == "update":
            return [TextContent(
                type="text",
                text=json.dumps({
                    "tracker_id": tracker_id,
                    "milestone_added": milestone,
                    "status": "updated",
                    "message": f"Milestone '{milestone}' recorded successfully.",
                }, indent=2)
            )]
        else:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "tracker_id": tracker_id,
                    "status": "active",
                    "completion_percentage": random.randint(10, 75),
                    "message": "Progress retrieved successfully.",
                }, indent=2)
            )]

    # ── Tool 5: get_learning_standards ────────────────────────────────────
    elif name == "get_learning_standards":
        subject = arguments.get("subject", "mathematics")
        grade = arguments.get("grade", "5")
        country = arguments.get("country", "IN")

        standards = {
            "mathematics": {
                "5": ["Number sense and operations", "Basic geometry", "Measurement", "Data handling"],
                "8": ["Algebra fundamentals", "Geometry and mensuration", "Statistics", "Linear equations"],
                "10": ["Quadratic equations", "Trigonometry basics", "Probability", "Coordinate geometry"],
            },
            "science": {
                "5": ["Plants and animals", "Materials and matter", "Forces and motion", "Earth and sky"],
                "8": ["Microorganisms", "Metals and non-metals", "Force and pressure", "Stars and solar system"],
                "10": ["Chemical reactions", "Life processes", "Electricity", "Light reflection and refraction"],
            },
            "english": {
                "5": ["Reading comprehension", "Basic grammar", "Creative writing", "Vocabulary building"],
                "8": ["Advanced reading", "Essay writing", "Literature analysis", "Grammar and usage"],
                "10": ["Critical reading", "Formal and informal writing", "Poetry appreciation", "Communication skills"],
            },
        }

        subject_standards = standards.get(subject.lower(), {})
        grade_standards = subject_standards.get(grade, ["Core competencies aligned with national curriculum"])

        return [TextContent(
            type="text",
            text=json.dumps({
                "subject": subject,
                "grade": grade,
                "country": country,
                "curriculum_board": "NCERT" if country == "IN" else "National Curriculum",
                "learning_standards": grade_standards,
                "source": "https://ncert.nic.in" if country == "IN" else "https://curriculum.gov",
            }, indent=2)
        )]

    else:
        return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
