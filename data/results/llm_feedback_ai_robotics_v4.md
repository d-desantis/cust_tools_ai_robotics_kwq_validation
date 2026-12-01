# Query refinement brief: ai_robotics / v4

## Relevance definition (labeling rubric)
AI-powered robotics (embodied AI / physical AI): a physically embodied machine (robot arm, mobile/humanoid/legged robot, etc.) that senses and acts on the physical world, where a learned or AI-based component is essential to perception, decision or control. Both tests must hold: (1) embodiment, (2) AI dependence. Exclude software-only agents, RPA, fixed-sequence or purely teleoperated robots, and "robot" used metaphorically (web crawlers, chatbots). Grey zones, to decide when labeling: classical autonomy (SLAM, MPC, motion planning), autonomous vehicles, defence drones. Sources: "AI and robotics" Definitions tab and "AI-powered robotics" Working Definition tab.

## Current query (v4)
```
( ( "embodied AI" OR "embodied artificial intelligence" OR "embodied intelligence" OR "physical AI" OR "robot learning" OR "robotic foundation model" OR "robot foundation model" OR "vision language action" OR "cognitive robotics" OR "robotic vision" OR "AI-powered robot" OR "AI-enabled robot" OR "AI robot" OR "intelligent robot" ) OR ( (robot* OR humanoid* OR cobot* OR "robotics and autonomous systems") AND ("artificial intelligence" OR "machine learning" OR "deep learning" OR "neural network" OR "reinforcement learning" OR "imitation learning" OR "learning from demonstration" OR "programming by demonstration" OR "behavior cloning" OR "behaviour cloning" OR "large language model" OR "foundation model" OR "computer vision" OR "vision language model") ) ) AND NOT ("robotic process automation" OR RPA OR chatbot* OR "web crawler")
```

## Measured precision (labels in this version's random sample)
- Scores are 1-5 (5 = clearly on-topic). Relevant = 4-5, not relevant = 1-2, borderline = 3.
- Precision uses only the RANDOM docs. Each example below is tagged random / closest / farthest (the latter two are the docs nearest to and farthest from the result set's centroid, picked on purpose, not random).
- Random sample size: 20 | scored: 20 (relevant 17, not relevant 1, borderline 2) | mean score 4.35
- Estimated precision: 94.4% (95% Wilson CI 74.2% to 99.0%)

## False positives (scored 1-2): what to exclude or tighten
- [score 1, random] Single Photon Avalanche Diode based Vision Sensor with On-Chip Memristive Spiking Neuromorphic Processing (2020) | cos_to_definition=0.75 | query terms found in title: none (matched via abstract/other field) | note: Robotics is mentioned in the abstract as a potential application of the explored tech. AI is not really mentioned
- [score 2, farthest] Assessment of ChatGPT-4 in Family Medicine Board Examinations: An Observational Study Using Advanced AI Learning and Analytical Methods (Preprint) (2024) | cos_to_definition=0.51 | query terms found in title: none (matched via abstract/other field) | note: Uses ChatGPT to see if it gets results right on medical board exam. Robot is mentioned in passing but is not part of the work or relevant to robotics
- [score 1, farthest] Strategic priorities of social production digitalization: world experience (2021) | cos_to_definition=0.46 | query terms found in title: none (matched via abstract/other field) | note: Tough one to discern. Talks about AI & Robotics from an economic standpoint
- [score 2, farthest] Interviews with Cynthia Breazeal (2004) | cos_to_definition=0.56 | query terms found in title: none (matched via abstract/other field) | note: This is from an interview with Robotics experts. They likely touch on AI but it is unclear from the text if that is the case and it is not research about driving Robotics with AI but it might be discussed in the interview
- [score 2, farthest] BLOCKCHAIN AND ITS APPLICATION IN THE DEFENCE SECTOR (2024) | cos_to_definition=0.49 | query terms found in title: none (matched via abstract/other field) | note: This is really about blockchain application in defense. Mentions AI and Robotics in passing

## True positives (scored 4-5): what to keep
- [score 5, closest] Research on Robotics Multi-Modal Perception and Adaptive Control Methods based on Deep Learning (2025) | cos_to_definition=0.90
- [score 5, random] Neural Network-Based Learning Impedance Control for a Robot (2001) | cos_to_definition=0.87
- [score 5, random] DreamArrangement: Learning Language-conditioned Robotic Rearrangement of Objects via Denoising Diffusion and VLM Planner (2024) | cos_to_definition=0.88
- [score 5, closest] Deep Reinforcement Learn In Robotics Challenges and Applications (2023) | cos_to_definition=0.91
- [score 5, random] Multi-Scale Control for Safe and Compliant Robotic Machining: A Unified Framework Perspective (2026) | cos_to_definition=0.83
- [score 4, random] Embodied AI and Humanoid Robots: A Chill Guide (2026) | cos_to_definition=0.94 | note: This doc seems to be catching all the right terms. I have questions about its validity as a scientific work which is why it is a 4. I can't tell if actual experimentation or work was done or if this is a bad example we caught by chance. No specific changes but I had to note it
- [score 5, random] Accounting for Hysteresis in the Forward Kinematics of Nonlinearly-Routed Tendon-Driven Continuum Robots via a Learned Deep Decoder Network (2024) | cos_to_definition=0.84
- [score 4, random] PDP: Physics-Based Character Animation via Diffusion Policy (2024) | cos_to_definition=0.79 | note: Unclear if Robot testing or activity happens. AI results directly to robotic control though
- [score 5, random] Design and Research of Pharmacy Management Robot Based on Artificial Intelligence (2025) | cos_to_definition=0.76
- [score 5, random] Unit Layout Design Supporting System of Cell Assembly Machine Using Two Robots by Reinforcement Learning (2016) | cos_to_definition=0.87
- [score 5, closest] Learning for a Robot: Deep Reinforcement Learning, Imitation Learning, Transfer Learning (2021) | cos_to_definition=0.90
- [score 5, random] Use of Computer Vision for White Line Detection for Robotic Applications (2019) | cos_to_definition=0.83
- [score 5, random] Do What? Teaching Vision-Language-Action Models to Reject the Impossible (2025) | cos_to_definition=0.87
- [score 5, random] INTERACTIVE TOYS (ARTIFICIAL INTELLIGENCE) (2019) | cos_to_definition=0.81
- [score 4, random] Efficient batch size detection of apple fruit in a plantation environment (2024) | cos_to_definition=0.65 | note: AI models for object detection but specifically robot action arms for a specific purpose
- [score 4, random] A Distributed Actor‐Critic Learning Approach for Affine Formation Control of Multi‐Robots With Unknown Dynamics (2025) | cos_to_definition=0.84 | note: Robotics driven by algorithm. Not sure if it's technically AI or not, but probably qualifies
- [score 5, random] Curriculum-guided deep reinforcement learning with fuzzy rewards for autonomous push-grasp manipulation in cluttered environments (2026) | cos_to_definition=0.83
- [score 5, random] Motion Planning for Three-Branch Space Robotic System (2025) | cos_to_definition=0.85
- [score 4, random] Mean-Variance Policy Iteration for Risk-Averse Reinforcement Learning (2022) | cos_to_definition=0.81 | note: This is about decision making and powering robotics but I'm not sure if MVPI is considered AI. I'm allowing it with a high score though
- [score 5, closest] Robotic Manipulation Based on 3D Vision (2020) | cos_to_definition=0.90

## Borderline (scored 3)
- [score 3, random] Fault-Tolerant Multi-Agent Optimization (2016) | cos_to_definition=0.67 | note: AI multi-agent optimization with robotics as a potential application
- [score 3, closest] A Comprehensive Study on Reinforcement Learning for High-Precision Robotic Systems (2023) | cos_to_definition=0.90 | note: AI with an intent to use with robotics but it's unclear how much was actually done
- [score 3, random] Attention mechanisms in Spiking Neural Networks: From neural encoding to hardware implementation (2026) | cos_to_definition=0.73 | note: Sounds like AI but not completely focused on robotics applications. More a mention of possible use in robotics
- [score 3, farthest] Anatomy-Specific Classification Model Using Label-Free FLIm to Aid Intraoperative Surgical Guidance of Head and Neck Cancer (2023) | cos_to_definition=0.50 | note: Explores AI identification of tumors. Only mentions robotics in the sense that better identification is better for surgery whether by human or robot

_Notes: only titles are stored locally, so "terms found in title" is a heuristic; a false positive may match through its abstract.
Ask the LLM for specific NOT terms, phrase changes or FoR filters, and to flag which query branch produced each false positive._
