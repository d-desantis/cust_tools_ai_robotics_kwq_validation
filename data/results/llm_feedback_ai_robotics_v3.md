# Query refinement brief: ai_robotics / v3

## Relevance definition (labeling rubric)
AI-powered robotics (embodied AI / physical AI): a physically embodied machine (robot arm, mobile/humanoid/legged robot, etc.) that senses and acts on the physical world, where a learned or AI-based component is essential to perception, decision or control. Both tests must hold: (1) embodiment, (2) AI dependence. Exclude software-only agents, RPA, fixed-sequence or purely teleoperated robots, and "robot" used metaphorically (web crawlers, chatbots). Grey zones, to decide when labeling: classical autonomy (SLAM, MPC, motion planning), autonomous vehicles, defence drones. Sources: "AI and robotics" Definitions tab and "AI-powered robotics" Working Definition tab.

## Current query (v3)
```
( "embodied AI" OR "embodied artificial intelligence" OR "embodied intelligence" OR "physical AI" OR "robot learning" OR "robotic foundation model" OR "robot foundation model" OR "vision language action" OR "cognitive robotics" OR "robotic vision" OR "AI-powered robot" OR "AI-enabled robot" OR "AI robot" OR "intelligent robot" ) OR ( (robot* OR humanoid* OR cobot* OR "robotics and autonomous systems") AND ("artificial intelligence" OR "machine learning" OR "deep learning" OR "neural network" OR "reinforcement learning" OR "imitation learning" OR "learning from demonstration" OR "large language model" OR "foundation model" OR "computer vision" OR "vision language model") AND NOT ("robotic process automation" OR RPA OR chatbot* OR "web crawler") )
```

## Measured precision (labels in this version's random sample)
- Scores are 1-5 (5 = clearly on-topic). Relevant = 4-5, not relevant = 1-2, borderline = 3.
- Precision uses only the RANDOM docs. Each example below is tagged random / closest / farthest (the latter two are the docs nearest to and farthest from the result set's centroid, picked on purpose, not random).
- Random sample size: 20 | scored: 20 (relevant 11, not relevant 5, borderline 4) | mean score 3.45
- Estimated precision: 68.8% (95% Wilson CI 44.4% to 85.8%)

## False positives (scored 1-2): what to exclude or tighten
- [score 2, random] What Do We Know About How Generative AI is Being Used for Patient-Centered Communication? A Scoping Review (2026) | cos_to_definition=0.65 | query terms found in title: none (matched via abstract/other field) | note: Mentions AI but not related to robotics
- [score 1, random] Recent advances in emerging neuromorphic computing and perception devices (2021) | cos_to_definition=0.81 | query terms found in title: none (matched via abstract/other field) | note: This is even less a
- [score 1, random] Impact of The Fourth Industrial Revolution on Vietnamese Legislation on Female Employment Law: The Issues Raised in Improving the Law Governing the Employment of Female Workers (2023) | cos_to_definition=0.57 | query terms found in title: none (matched via abstract/other field) | note: Not AI or Robotics. These were mentioned terms in the context of jobs that are on the rise these days
- [score 1, farthest] Driving Sustainable Retention: A Collaborative Analysis of Transformational Leadership, Training, and Decent Work under SDG-8 (2026) | cos_to_definition=0.43 | query terms found in title: none (matched via abstract/other field) | note: Robotics is only mentioned in a citation that was somehow erronously included in the abstract
- [score 2, random] Shaped-Based Tightly Coupled IMU/Camera Object-Level SLAM (2023) | cos_to_definition=0.81 | query terms found in title: none (matched via abstract/other field) | note: Paper about SLAM methods and how they can be improved rather than actual use with robotics
- [score 1, farthest] Abstract 636: Coculture model for investigating cellular interactions between colorectal tumor organoids and cancer-associated fibroblasts (2024) | cos_to_definition=0.41 | query terms found in title: none (matched via abstract/other field) | note: Uses a robotic arm to achieve throughput on a bio test. AI is directed at cellular interaction models. Not an AI and Robotics paper at all
- [score 1, random] Public perspectives on Healthcare and Artificial Intelligence (AI) (2021) | cos_to_definition=0.64 | query terms found in title: artificial intelligence | note: This is a perspectives paper and probably shouldn't be in the results. It mentions chatbots, which I think is a NOT function in our search. While it mentions robots, it's not about developing AI or robots
- [score 1, farthest] Australia in 2030: what is our path to health for all? (2021) | cos_to_definition=0.43 | query terms found in title: none (matched via abstract/other field) | note: This is a data artifact with the abstract being the table of contentts w/ a description. Filter out CHAPTER in the future?
- [score 1, farthest] Translating virome analyses to support biosecurity, on-farm management, and crop breeding (2023) | cos_to_definition=0.44 | query terms found in title: none (matched via abstract/other field) | note: Mentions automation and robotics for purposes of testing biomedical aplications (viromes)

## True positives (scored 4-5): what to keep
- [score 4, random] ETPNav: Evolving Topological Planning for Vision-Language Navigation in Continuous Environments (2024) | cos_to_definition=0.84 | note: Paper works on visual AI algorithm for robots though it is not clear if tests were run with robots
- [score 5, closest] Deep Learning for Robotics (2021) | cos_to_definition=0.91
- [score 5, closest] Deep Learning-based Target Following and Obstacle Avoidance Methods in Mobile Robots (2022) | cos_to_definition=0.92
- [score 5, random] SIGN: War-driving Free Indoor Navigation Using Coded Visual Tags (2018) | cos_to_definition=0.87 | note: Includes robot experiments with the SIGN navigation approach
- [score 5, random] RoboVerse: A Unified Platform, Benchmark and Dataset for Scalable and Generalizable Robot Learning (2025) | cos_to_definition=0.90
- [score 4, random] Real-Time Landform Feature Detection and Segmentation Based on Heterogeneous MPSoCs for Lunar Robotic Exploration (2025) | cos_to_definition=0.68 | note: Direct AI application limited to robotic applications but not actual robotics tested or used
- [score 4, random] Relevant Safety Falsification by Automata Constrained Reinforcement Learning (2022) | cos_to_definition=0.84 | note: Direct AI application with robotic application
- [score 5, closest] Enhancing Robotic Adaptability: Integrating Unsupervised Trajectory Segmentation and Conditional ProMPs for Dynamic Learning Environments (2024) | cos_to_definition=0.91 | note: Direct AI application to robots and their movement.
- [score 5, random] Soft Robotics in Body Assistance: An Intelligent Rehabilitation Device with Soft Continuum Actuation (2021) | cos_to_definition=0.81 | note: Medical device with integrated "embodied intelligence" which is presumably some type of AI
- [score 5, closest] Deep Learning in Robotics: A Review of Recent Research (2017) | cos_to_definition=0.91
- [score 4, random] Siamese Network with Dual Attention for EEG-Driven Social Learning: Bridging the Human-Robot Gap in Long-Tail Autonomous Driving (2025) | cos_to_definition=0.80 | note: EEG and Siamese CNN for autonomous and semi-autonomous driving. Seems there are robotic HIL simulations
- [score 4, random] An Incremental Approach for Multi-Agent Deep Reinforcement Learning for Multicriteria Missions (2023) | cos_to_definition=0.85 | note: Paper about training and networking multiple mobile robots with AI. Only rated 4 because it sounds like it was a simulated test rather than actual robots used
- [score 5, random] Multi-Branch Multi-Scale Channel Fusion Graph Convolutional Networks With Transfer Cost for Robotic Tactile Recognition Tasks (2025) | cos_to_definition=0.79
- [score 5, random] Learning behavior fusion from demonstration (2008) | cos_to_definition=0.89 | note: Validated in simulated and real world (meaning with robotics)
- [score 5, random] A Robot Human‐Like Learning Framework Applied to Unknown Environment Interaction (2022) | cos_to_definition=0.92 | note: Learning from Demonstration (LfD) was tested on robots based on human movements. We should include LfD and similar in future quereis

## Borderline (scored 3)
- [score 3, random] Crystallography companion agent for high-throughput materials discovery (2021) | cos_to_definition=0.71 | note: The only mention of robotics is that the AI development is to support robotic labs
- [score 3, random] EEG-Based Inverse Reinforcement Learning for Safety-Oriented Global Path Planning in Dynamic Environments (2025) | cos_to_definition=0.84 | note: AI reinforcement learning but only mentions that it EEG signal classification have enabled real-time human-robot interaction. No indication of any robot interaction in the testing
- [score 3, random] Application of kohonen neural networks to search for regions of interest in the detection and recognition of objects (2019) | cos_to_definition=0.70 | note: AI algorithms for object detection - General "this is useful for robots"
- [score 3, random] Fast and Incremental Loop Closure Detection Using Proximity Graphs (2020) | cos_to_definition=0.75
- [score 3, closest] A Comprehensive Study on Reinforcement Learning for High-Precision Robotic Systems (2023) | cos_to_definition=0.90 | note: AI with an intent to use with robotics but it's unclear how much was actually done

_Notes: only titles are stored locally, so "terms found in title" is a heuristic; a false positive may match through its abstract.
Ask the LLM for specific NOT terms, phrase changes or FoR filters, and to flag which query branch produced each false positive._
