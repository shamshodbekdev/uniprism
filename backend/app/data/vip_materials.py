"""VIP exclusive cue cards (IELTS Speaking Part 2 + Part 3), served by GET /vip/materials.

Each card has a band 7+ plan and phrases. Add new cards at the top: the app
shows them in this order.
"""

VIP_CUE_CARDS: tuple[dict, ...] = (
    {
        "id": "vip-skill-online",
        "topic": "Describe a skill you learned from the internet.",
        "points": (
            "what the skill is",
            "where and how you learned it",
            "how long it took you",
        ),
        "explain": "and explain how this skill has helped you.",
        "plan": (
            "Open with the skill and one vivid detail (the first video you watched).",
            "Give the process in time order: first, after a week, by the end.",
            "Finish with a concrete result and how you feel about it now.",
        ),
        "phrases": (
            "I picked it up from a series of tutorials",
            "it was a steep learning curve at first",
            "once it clicked, I made rapid progress",
            "it has paid off in ways I didn't expect",
        ),
        "part3": (
            "Is learning online as effective as learning from a teacher?",
            "What skills will young people need in twenty years?",
            "Why do some people give up on learning new skills?",
        ),
    },
    {
        "id": "vip-decision",
        "topic": "Describe an important decision you made.",
        "points": (
            "what the decision was",
            "when you made it",
            "who helped you decide",
        ),
        "explain": "and explain why it was important to you.",
        "plan": (
            "State the decision in one clear sentence, then set the scene.",
            "Weigh the options you had: on the one hand, on the other hand.",
            "Reflect: would you make the same choice again, and why?",
        ),
        "phrases": (
            "I was torn between two options",
            "after weighing up the pros and cons",
            "it turned out to be a turning point",
            "looking back, I have no regrets",
        ),
        "part3": (
            "Should parents make important decisions for their children?",
            "Do people make better decisions when they are older?",
            "Why do some people find it hard to make decisions?",
        ),
    },
    {
        "id": "vip-city-change",
        "topic": "Describe a place in your city that has changed a lot.",
        "points": (
            "where it is",
            "what it was like before",
            "what it is like now",
        ),
        "explain": "and explain how you feel about these changes.",
        "plan": (
            "Contrast past and present with used to and has become.",
            "Use two senses: what you see and what you hear there now.",
            "Give a balanced opinion: what improved, what was lost.",
        ),
        "phrases": (
            "it used to be a quiet neighbourhood",
            "it has been completely transformed",
            "it has lost some of its charm",
            "on balance, I think the changes are positive",
        ),
        "part3": (
            "What are the advantages of living in a big city?",
            "Should old buildings be protected or replaced?",
            "How will cities in your country change in the future?",
        ),
    },
    {
        "id": "vip-inspiring-person",
        "topic": "Describe a person who inspired you to study harder.",
        "points": (
            "who this person is",
            "how you know them",
            "what they did or said",
        ),
        "explain": "and explain why they inspired you.",
        "plan": (
            "Introduce the person with one trait that defines them.",
            "Tell one specific moment, with what they said in their words.",
            "Show the effect: what you changed and what happened next.",
        ),
        "phrases": (
            "they set a great example for me",
            "what struck me most was",
            "it gave me the push I needed",
            "I still think about their advice",
        ),
        "part3": (
            "Who are better role models: celebrities or family members?",
            "How can teachers motivate students who are not interested?",
            "Is competition between students a good thing?",
        ),
    },
    {
        "id": "vip-goal-abroad",
        "topic": "Describe a goal you would like to achieve in another country.",
        "points": (
            "what the goal is",
            "which country",
            "what you need to do to achieve it",
        ),
        "explain": "and explain why you want to achieve it there.",
        "plan": (
            "Name the goal and the country in the first sentence.",
            "Use future forms: I'm planning to, I hope to, I'll need to.",
            "End with what achieving it would mean for you and your family.",
        ),
        "phrases": (
            "it has been a dream of mine for years",
            "I'm determined to make it happen",
            "the biggest obstacle will be",
            "it would open up a lot of opportunities",
        ),
        "part3": (
            "Why do many young people want to study abroad?",
            "What problems might students face in a foreign country?",
            "Is it better to work in your home country after studying abroad?",
        ),
    },
    {
        "id": "vip-technology",
        "topic": "Describe a piece of technology you could not live without.",
        "points": (
            "what it is",
            "when you got it",
            "how often you use it",
        ),
        "explain": "and explain why it is so important to you.",
        "plan": (
            "Avoid the obvious phone answer, or make it personal and specific.",
            "Give two uses with a short example for each.",
            "Admit one downside, then explain why it is still worth it.",
        ),
        "phrases": (
            "it has become part of my daily routine",
            "I rely on it for",
            "I'd be completely lost without it",
            "the downside is that it can be addictive",
        ),
        "part3": (
            "Has technology made people's lives easier or more stressful?",
            "Should children be allowed to use smartphones?",
            "What technology will change education the most?",
        ),
    },
)
