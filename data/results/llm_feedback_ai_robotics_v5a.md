# Query refinement brief: ai_robotics / v5a

## Relevance definition (labeling rubric)
AI-powered robotics (embodied AI / physical AI): a physically embodied machine (robot arm, mobile/humanoid/legged robot, etc.) that senses and acts on the physical world, where a learned or AI-based component is essential to perception, decision or control. Both tests must hold: (1) embodiment, (2) AI dependence. Exclude software-only agents, RPA, fixed-sequence or purely teleoperated robots, and "robot" used metaphorically (web crawlers, chatbots). Grey zones, to decide when labeling: classical autonomy (SLAM, MPC, motion planning), autonomous vehicles, defence drones. Sources: "AI and robotics" Definitions tab and "AI-powered robotics" Working Definition tab.

## Current query (v5a)
```
( ( "embodied AI" OR "embodied artificial intelligence" OR "embodied intelligence" OR "physical AI" OR "robot learning" OR "robotic foundation model" OR "robot foundation model" OR "vision language action" OR "cognitive robotics" OR "robotic vision" OR "AI-powered robot" OR "AI-enabled robot" OR "AI robot" OR "intelligent robot" ) OR ( (robot* OR humanoid* OR cobot* OR "robotics and autonomous systems") AND ("artificial intelligence" OR "machine learning" OR "deep learning" OR "neural network" OR "reinforcement learning" OR "imitation learning" OR "learning from demonstration" OR "programming by demonstration" OR "behavior cloning" OR "behaviour cloning" OR "large language model" OR "foundation model" OR "computer vision" OR "vision language model") ) ) AND NOT ("robotic process automation" OR RPA OR chatbot* OR "web crawler" OR blockchain* OR cryptocurrenc* OR copyright* OR robotization OR robotisation)
```

## Measured precision (labels in this version's random sample)
- Scores are 1-5 (5 = clearly on-topic). Relevant = 4-5, not relevant = 1-2, borderline = 3.
- Precision uses only the RANDOM docs. Each example below is tagged random / closest / farthest (the latter two are the docs nearest to and farthest from the result set's centroid, picked on purpose, not random).
- Random sample size: 20 | scored: 19 (relevant 11, not relevant 6, borderline 2) | mean score 3.68
- Estimated precision: 64.7% (95% Wilson CI 41.3% to 82.7%)

## False positives (scored 1-2): what to exclude or tighten
- [score 1, farthest] Toward Modern Pesticide Use Reduction Strategies in Advancing Precision Agriculture: A Bibliometric Review (2025) | cos_to_definition=0.50 | query terms found in title: none (matched via abstract/other field) | note: Review paper mostly about AI for pesticide uses. Robotics is briefly mentioned
- [score 2, random] Hardware-aware 3D Model Workload Selection and Characterization for Graphics and ML Applications (2022) | cos_to_definition=0.72 | query terms found in title: none (matched via abstract/other field) | note: AI Hardware paper, Mentions robotics as a potential application
- [score 2, random] JoyNexus: Service-Oriented Multi-Tenant Post-Training for VLA Models (2026) | cos_to_definition=0.74 | query terms found in title: none (matched via abstract/other field) | note: Computer applications that can be used by robotics but other things as well. Not actually sure if Vision-Language-ACtion is AI or not
- [score 2, farthest] Analysis of The Effectiveness of the BukuWarung Application as a Financial Management Tool for MSMEs (2024) | cos_to_definition=0.51 | query terms found in title: none (matched via abstract/other field) | note: Robotics is just mentioned as a recent technology, not a research topic. AI isn't treated differently in this pub. It is a financial publication paper
- [score 2, random] Mathematical Foundations of Camera Models and Projection Techniques in Computer Graphics (2026) | cos_to_definition=0.73 | query terms found in title: none (matched via abstract/other field) | note: Review paper about mathematics behind computer graphics from Camera models. Mentions that this is something robotics can use but isn't about robotics
- [score 2, random] Robust static hand gesture recognition: harnessing sparsity of deeply learned features (2023) | cos_to_definition=0.70 | query terms found in title: none (matched via abstract/other field)
- [score 2, farthest] Harmony through Order: Unveiling the Pivotal Role of Structural Precision in Assembling Phthalocyanines and Porphyrins (2024) | cos_to_definition=0.50 | query terms found in title: none (matched via abstract/other field) | note: This is a chemistry paper that leverages robotic systems to manage high throughput testing devices with an AI decision algorithm. It is finding the right terms but the wrong application
- [score 1, farthest] As the Epitome of Talent: John von Neumann and Hungarian-born Scientists Around Him (2023) | cos_to_definition=0.55 | query terms found in title: none (matched via abstract/other field) | note: A paper about someone who worked in AI and robotics but not an AI and robotics paper itself
- [score 2, random] MosaicThinker: On-Device Visual Spatial Reasoning for Embodied AI via Iterative Construction of Space Representation (2026) | cos_to_definition=0.82 | query terms found in title: embodied AI
- [score 2, farthest] Legal Governance of Brain Data Derived from Artificial Intelligence (2021) | cos_to_definition=0.51 | query terms found in title: artificial intelligence | note: Abstract uses the term robotic system to describe AI decision making, not an actual physical robot
- [score 2, random] Should you trust industrial robots (2021) | cos_to_definition=0.83 | query terms found in title: robot*

## True positives (scored 4-5): what to keep
- [score 5, random] Super-twisting ZNN for coordinated motion control of multiple robot manipulators with external disturbances suppression (2020) | cos_to_definition=0.83
- [score 5, random] Real-Time Scene Segmentation Using a Light Deep Neural Network Architecture for Autonomous Robot Navigation on Construction Sites (2019) | cos_to_definition=0.82
- [score 5, random] A Mapping Approach of Virtual-Real UR10 Twins Based on Long Short-Term Memory Neural Net (2019) | cos_to_definition=0.87
- [score 4, random] Research on Robot Feature Point Detection and Target Reconstruction Suitable For Agricultural Applications in Alpine Forest Terrain (2024) | cos_to_definition=0.79 | note: This is an application of automated robotics. This seems valid to me
- [score 5, random] A Collaborative Approach to the Simultaneous Multi-Joint Control of a Prosthetic Arm (2015) | cos_to_definition=0.84
- [score 4, random] Improved Adaptive Sliding Mode Control Using Quasi-Convex Functions and Neural Network-Assisted Time-Delay Estimation for Robotic Manipulators (2025) | cos_to_definition=0.86 | note: AI or decision making algorithm for specifically controlling robotic movement
- [score 5, random] Geometry-aware Policy Imitation (2025) | cos_to_definition=0.86
- [score 5, closest] Integrating Computer Vision and Natural Language Instruction for Collaborative Robot Human-Robot Interaction (2020) | cos_to_definition=0.90
- [score 5, random] Real-Time Trajectory Tracking Of Mobile Robots Based On Sliding Mode Control Using Irbfnns (2009) | cos_to_definition=0.86
- [score 5, closest] Cognitive Discrepancy-Guided Autonomous Exploration for Mobile Robots (2025) | cos_to_definition=0.91
- [score 5, closest] Efficient Robot Learning from Diverse Data (2026) | cos_to_definition=0.91
- [score 4, random] CLASSIFICATION OF sEMG SIGNALS USING INTEGRATED NEURAL NETWORK WITH SMALL SIZED TRAINING DATA (2012) | cos_to_definition=0.75
- [score 4, closest] Perception-Driven Neural-Based Potentials for Mobile Robot Control (2025) | cos_to_definition=0.91 | note: Looks like a AI model for robot motion specifically
- [score 5, random] Time-Varying Target Predictive Entrapment Based on Gene Regulatory Network and Sliding Mode Control (2025) | cos_to_definition=0.82
- [score 5, closest] Efficient Integration of Deep Reinforcement Learning in Robotic Systems through Simplified Real-Time Command Processing (2025) | cos_to_definition=0.90
- [score 5, random] Dual-Attention Heterogeneous GNN for Multi-robot Collaborative Area Search via Deep Reinforcement Learning (2026) | cos_to_definition=0.85

## Borderline (scored 3)
- [score 3, random] A Systematic Study on Reinforcement Learning Based Applications (2023) | cos_to_definition=0.78 | note: Systemic study on RL that could affect robotics but isn't limited to that
- [score 3, random] Convex Relaxations for Pose Graph Optimization With Outliers (2018) | cos_to_definition=0.81

_Notes: only titles are stored locally, so "terms found in title" is a heuristic; a false positive may match through its abstract.
Ask the LLM for specific NOT terms, phrase changes or FoR filters, and to flag which query branch produced each false positive._
