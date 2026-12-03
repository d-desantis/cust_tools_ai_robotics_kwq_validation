# Query refinement brief: ai_robotics / v5

## Relevance definition (labeling rubric)
AI-powered robotics (embodied AI / physical AI): a physically embodied machine (robot arm, mobile/humanoid/legged robot, etc.) that senses and acts on the physical world, where a learned or AI-based component is essential to perception, decision or control. Both tests must hold: (1) embodiment, (2) AI dependence. Exclude software-only agents, RPA, fixed-sequence or purely teleoperated robots, and "robot" used metaphorically (web crawlers, chatbots). Grey zones, to decide when labeling: classical autonomy (SLAM, MPC, motion planning), autonomous vehicles, defence drones. Sources: "AI and robotics" Definitions tab and "AI-powered robotics" Working Definition tab.

## Current query (v5)
```
( ( "embodied AI" OR "embodied artificial intelligence" OR "embodied intelligence" OR "physical AI" OR "robot learning" OR "robotic foundation model" OR "robot foundation model" OR "vision language action" OR "cognitive robotics" OR "robotic vision" OR "AI-powered robot" OR "AI-enabled robot" OR "AI robot" OR "intelligent robot" ) OR ( (robot* OR humanoid* OR cobot* OR "robotics and autonomous systems") AND ("artificial intelligence" OR "machine learning" OR "deep learning" OR "neural network" OR "reinforcement learning" OR "imitation learning" OR "learning from demonstration" OR "programming by demonstration" OR "behavior cloning" OR "behaviour cloning" OR "large language model" OR "foundation model" OR "computer vision" OR "vision language model") ) ) AND NOT ("robotic process automation" OR RPA OR chatbot* OR "web crawler" OR blockchain* OR cryptocurrenc* OR copyright* OR robotization OR robotisation)
```

## Measured precision (labels in this version's random sample)
- Scores are 1-5 (5 = clearly on-topic). Relevant = 4-5, not relevant = 1-2, borderline = 3.
- Precision uses only the RANDOM docs. Each example below is tagged random / closest / farthest (the latter two are the docs nearest to and farthest from the result set's centroid, picked on purpose, not random).
- Random sample size: 20 | scored: 20 (relevant 13, not relevant 3, borderline 4) | mean score 4.00
- Estimated precision: 81.2% (95% Wilson CI 57.0% to 93.4%)

## False positives (scored 1-2): what to exclude or tighten
- [score 2, random] Spectral Convolutional Neural Network Chip for In-sensor Edge Computing of Incoherent Natural Light (2024) | cos_to_definition=0.69 | query terms found in title: neural network | note: neural network paper that has broad reaching application to robotics but not a specific level function powering their function
- [score 2, random] An Overview on Applications of Artificial Intelligence in Pharmacy (2024) | cos_to_definition=0.68 | query terms found in title: artificial intelligence | note: Robotics applications are mentioned but this is largely a review of AI in pharmacy paper
- [score 1, farthest] Analysis of The Effectiveness of the BukuWarung Application as a Financial Management Tool for MSMEs (2024) | cos_to_definition=0.51 | query terms found in title: none (matched via abstract/other field) | note: Robotics is just mentioned as a recent technology, not a research topic. AI isn't treated differently in this pub. It is a financial publication paper
- [score 2, farthest] Harmony through Order: Unveiling the Pivotal Role of Structural Precision in Assembling Phthalocyanines and Porphyrins (2024) | cos_to_definition=0.50 | query terms found in title: none (matched via abstract/other field) | note: This is a chemistry paper that leverages robotic systems to manage high throughput testing devices with an AI decision algorithm. It is finding the right terms but the wrong application
- [score 1, farthest] Toward Modern Pesticide Use Reduction Strategies in Advancing Precision Agriculture: A Bibliometric Review (2025) | cos_to_definition=0.50 | query terms found in title: none (matched via abstract/other field) | note: Review paper mostly about AI for pesticide uses. Robotics is briefly mentioned
- [score 1, farthest] As the Epitome of Talent: John von Neumann and Hungarian-born Scientists Around Him (2023) | cos_to_definition=0.55 | query terms found in title: none (matched via abstract/other field) | note: A paper about someone who worked in AI and robotics but not an AI and robotics paper itself
- [score 1, random] RETRACTED: Wave vibration and simulation in dissipative media described by irregular boundary surfaces: a mathematical formulation (2012) | cos_to_definition=0.54 | query terms found in title: none (matched via abstract/other field) | note: Paper has citations in the abstract information that mention robotics but the abstract and title do not indicate AI or robotics are the function of the paper
- [score 2, farthest] Legal Governance of Brain Data Derived from Artificial Intelligence (2021) | cos_to_definition=0.51 | query terms found in title: artificial intelligence | note: Abstract uses the term robotic system to describe AI decision making, not an actual physical robot

## True positives (scored 4-5): what to keep
- [score 5, random] Active Vision Control Policies for Face Recognition using Deep Reinforcement Learning (2022) | cos_to_definition=0.84
- [score 4, random] Edge Computing and its Application in Robotics: A Survey (2025) | cos_to_definition=0.86
- [score 5, random] Bridging the Sim-to-Real Noise Gap for Vision-Based UAV Flight via Dual-Channel Regulation Mechanism (2026) | cos_to_definition=0.79
- [score 5, random] Speech Recognition for the iCub Platform (2018) | cos_to_definition=0.73 | note: iCub is apparently a robotic system so this is valid
- [score 5, random] Distributionally Adaptive Meta Reinforcement Learning (2023) | cos_to_definition=0.82
- [score 5, random] Gamma-Nets: Generalizing Value Estimation over Timescale (2020) | cos_to_definition=0.72
- [score 5, closest] Efficient Integration of Deep Reinforcement Learning in Robotic Systems through Simplified Real-Time Command Processing (2025) | cos_to_definition=0.90
- [score 5, random] Learning Generalizable 3D Manipulation With 10 Demonstrations (2025) | cos_to_definition=0.89
- [score 5, random] Deep Learning based Quasi-consciousness Training for Robot Intelligent Model (2025) | cos_to_definition=0.89
- [score 5, random] Introduction and Initial Exploration to an Automatic Tennis Ball Collecting Machine (2017) | cos_to_definition=0.89
- [score 4, random] Knowledge-Guided Manipulation Using Multi-Task Reinforcement Learning (2026) | cos_to_definition=0.86 | note: Framework specifically for robotic arm function
- [score 4, closest] Perception-Driven Neural-Based Potentials for Mobile Robot Control (2025) | cos_to_definition=0.91 | note: Looks like a AI model for robot motion specifically
- [score 5, random] A Hierarchical Spatiotemporal Action Tokenizer for In-Context Imitation Learning in Robotics (2026) | cos_to_definition=0.87
- [score 5, random] Interactive Continual Learning Architecture for Long-Term Personalization of Home Service Robots (2024) | cos_to_definition=0.85
- [score 5, closest] Cognitive Discrepancy-Guided Autonomous Exploration for Mobile Robots (2025) | cos_to_definition=0.91
- [score 5, random] Path Planning for Mobile Robots Using an Improved Reinforcement Learning Scheme (2002) | cos_to_definition=0.90
- [score 5, closest] Integrating Computer Vision and Natural Language Instruction for Collaborative Robot Human-Robot Interaction (2020) | cos_to_definition=0.90
- [score 5, closest] Efficient Robot Learning from Diverse Data (2026) | cos_to_definition=0.91

## Borderline (scored 3)
- [score 3, random] StylePredict: Machine Theory of Mind for Human Driver Behavior From Trajectories (2020) | cos_to_definition=0.77 | note: Robotics applications have used this inference patter to help with autonomis driving. It's unclear if this is actively driving robotics or tested on it at all
- [score 3, random] Imitation Learning with Mid-Level Representations for Object Rearrangement (2022) | cos_to_definition=0.85 | note: Unlcear if there is robot involvement though this addresses items that are common to robotics and object manipulation
- [score 3, random] Behavior Tree Generation using Large Language Models for Sequential Manipulation Planning with Human Instructions and Feedback (2024) | cos_to_definition=0.87 | note: Looks like AI algorithms for planning with HITL feedback. Robotics is mentioned as the main reason for this but it could be used for more I think
- [score 3, random] Robust tube localization for Mars Sample Return: Lightweight YOLO-segmentation with angle-guided PnP (2026) | cos_to_definition=0.70 | note: Specific item detection that would require robotic arm action from the Mars Rover. No experiments have been run though. Gree area

_Notes: only titles are stored locally, so "terms found in title" is a heuristic; a false positive may match through its abstract.
Ask the LLM for specific NOT terms, phrase changes or FoR filters, and to flag which query branch produced each false positive._
