# Day 2: AI terms and how they fit together

**Domain:** Fundamentals of AI and ML (20%)

Many exam questions become easy once you know exactly what each word means. Today you learn the basic terms, how they fit inside each other, and how to tell them apart.

## Objectives

- [ ] Define AI, machine learning, deep learning, neural network, generative AI and agentic AI
- [ ] Draw how these terms fit inside each other
- [ ] Explain computer vision, NLP and large language models
- [ ] Tell a model from an algorithm, and training from inferencing
- [ ] Explain bias, fairness and fit

## Core concepts

### From AI to generative AI

Think of boxes inside boxes. Each step is a special kind of the step before it:

```flow
**Artificial intelligence (AI)**: machines that do tasks which normally need human intelligence
**Machine learning (ML)**: AI that learns patterns from data, not from rules that people write
**Deep learning**: ML that uses neural networks with many layers
**Generative AI (GenAI)**: deep learning models that create new content
```

- **AI** is the widest term. It includes systems with fixed rules, such as a program that follows "if the temperature is above 30, do this". So all ML is AI, but not all AI is ML.
- **ML** finds the rules itself. You show it thousands of emails marked "spam" or "not spam", and it learns the difference.
- A **neural network** is a model inspired by the brain. It has connected nodes in layers: an input layer, hidden layers and an output layer.
- **Deep learning** uses many hidden layers. It handles images, sound and language well, and it finds the useful features by itself. It usually needs more data and computing power than simpler ML.
- **Generative AI** creates text, images, audio, video or code. Other ML usually predicts or sorts: "this email is spam".

### Agentic AI

**Agentic AI** is a system that works towards a goal with little supervision. It plans steps, uses tools, looks at the results and decides what to do next.

Agentic AI isn't one more box inside generative AI. It is a **way to build a system**. Today, a large language model often does the thinking, and tools do the work.

| You ask | Generative AI answers | Agentic AI acts |
| --- | --- | --- |
| "I need to visit Melbourne on Friday" | Writes a suggested travel plan | Checks your calendar, compares flights, asks for approval and books |

Day 10 covers agents in detail.

### The terms side by side

| Term | Main idea | Typical result | Everyday example |
| --- | --- | --- | --- |
| Rule-based AI | People write the rules | A fixed decision | A chatbot with a menu of set answers |
| Machine learning | Learns from data | A prediction or a group | Spam filter |
| Deep learning | Many-layered neural networks | A prediction from complex data | Unlocking a phone with your face |
| Generative AI | Creates new content | Text, image, audio, video, code | An assistant that drafts an email |
| Agentic AI | Works towards a goal, with tools | Completed steps | An assistant that books a trip |

What do they share? They all aim to do tasks that normally need human intelligence. All except the rule-based kind depend on training data, so poor data gives poor results.

### Three terms about what AI works with

- **Computer vision** lets a computer understand images and video. Examples: finding a crack in a machine part, or counting cars.
- **Natural language processing (NLP)** lets a computer work with human language. Examples: finding the mood of a review, or translating a message.
- A **large language model (LLM)** is a very large deep learning model, trained on huge amounts of text. It can understand and generate language. Chat assistants are built on LLMs.

NLP is the **field**. An LLM is one **type of model** used in that field. NLP existed long before LLMs.

### Algorithm, model, training and inferencing

A recipe helps here:

| Term | Meaning | In the kitchen |
| --- | --- | --- |
| **Algorithm** | The method used to learn from data | The baking method |
| **Training** | Running the algorithm on data to find patterns | Baking |
| **Model** | The result of training | The finished cake |
| **Inferencing** (inference) | Using the trained model on new data | Serving a slice |

```flow
Training data and an algorithm
**Training** finds the patterns
A **model** is ready
**Inferencing**: new data goes in, and a prediction or an answer comes out
```

Training often takes a lot of time and computing power, but happens only now and then. Inferencing happens each time somebody uses the model. In normal use, a model **doesn't learn** from the questions that you ask it.

### Bias, fairness and fit

- **Bias** means that results are wrong in one direction, again and again. A common cause is data that doesn't represent everybody. If a hiring model learns mostly from the records of men, it may rate women lower.
- **Fairness** is the goal that a system doesn't treat people worse because of a group they belong to, such as gender or age.
- **Fit** describes how well the model learned the pattern in its data.

| Fit | On training data | On new data | Like a student who |
| --- | --- | --- | --- |
| **Underfitting** | Poor | Poor | Didn't study enough |
| **Good fit** | Good | Good | Understood the topic |
| **Overfitting** | Very good | Poor | Memorised the old exam papers |

Day 7 shows how to see fit in the metrics. Day 23 returns to bias and fairness.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Learns patterns from data without explicit rules" | Machine learning |
| "Neural network with many layers" | Deep learning |
| "Creates new text, images or code" | Generative AI |
| "Plans and completes several steps, uses tools" | Agentic AI |
| "Understands images or video" | Computer vision |
| "Understands human language" | NLP |
| "Uses a trained model on new data" | Inferencing |
| "Great on training data, poor on new data" | Overfitting |
| "Results are worse for one group of people" | Bias, a fairness problem |

- **Trap: AI and ML mean the same.** ML is one part of AI.
- **Trap: every chatbot is generative AI.** One with fixed menus and answers follows rules.
- **Trap: an algorithm is a model.** The algorithm is the method, and the model is the result.
- **Trap: a model learns from every question.** Learning happens in training. Inferencing only uses the model.
- **Trap: overfitting means that the model is excellent.** It memorised its data and fails on new data.

## Hands-on lab

This is a paper exercise. Take about 25 minutes.

- [ ] For each product, choose the **narrowest** term that fits: rule-based AI, ML, deep learning, GenAI or agentic AI. Write one reason.
- [ ] Cover the model answer until you have finished all ten.
- [ ] Compare your answers. Products can be built in several ways, so a different answer with a good reason can be right too.
- [ ] Draw the nested boxes from memory, and put one product in each.
- [ ] Add today's terms to your glossary, in your own words.

| Product | Model answer | Reason |
| --- | --- | --- |
| Thermostat that turns on below 18 °C | Rule-based | One fixed rule, and nothing is learned |
| Phone menu: "press 1 for sales" | Rule-based | Set choices and set answers |
| Email spam filter | ML | Learns from emails marked as spam |
| House price estimate from size and suburb | ML | Predicts a number from a table of past sales |
| Face unlock on a phone | Deep learning | Recognises complex patterns in images |
| Speech to text for meetings | Deep learning | Recognises patterns in sound |
| Tool that makes a picture from a sentence | GenAI | Creates a new image |
| Assistant that writes product descriptions | GenAI | Creates new text with an LLM |
| Assistant that finds a late parcel, contacts the courier and arranges a replacement | Agentic AI | Follows a goal through several steps with tools |
| Coding assistant that changes files, runs tests and corrects its own errors | Agentic AI | Acts, checks the result and decides the next step |

## Flashcards

- What is the relation between AI, ML and deep learning? :: Deep learning is part of ML, and ML is part of AI.
- What is a neural network? :: A model of connected nodes in layers, inspired by the brain.
- What makes deep learning "deep"? :: Many hidden layers in the neural network.
- What does generative AI do that other ML usually doesn't? :: It creates new content.
- What makes a system agentic? :: It works towards a goal, plans steps and uses tools with little supervision.
- What is NLP? :: The field of AI that works with human language.
- What is an LLM? :: A very large deep learning model, trained on huge amounts of text to understand and generate language.
- Algorithm or model: which one is the result of training? :: The model.
- What is inferencing? :: Using a trained model on new data.
- What is overfitting? :: Very good results on training data, but poor results on new data.
- What is underfitting? :: Poor results even on the training data.
- What is a common cause of bias in a model? :: Training data that doesn't represent everybody.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [AI and machine learning compared](https://aws.amazon.com/compare/the-difference-between-artificial-intelligence-and-machine-learning/)
- [Machine learning and deep learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-and-deep-learning/)
- [Choosing an AWS machine learning service](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/ml-guide.html)
- [What is a neural network?](https://aws.amazon.com/what-is/neural-network/)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What is agentic AI?](https://aws.amazon.com/what-is/agentic-ai/)
- [What are large language models?](https://aws.amazon.com/what-is/large-language-model/)
- [What is NLP?](https://aws.amazon.com/what-is/nlp/)
- [What is computer vision?](https://aws.amazon.com/what-is/computer-vision/)
- [Underfitting and overfitting](https://docs.aws.amazon.com/machine-learning/latest/dg/model-fit-underfitting-vs-overfitting.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** AI, ML and deep learning

A student asks how artificial intelligence, machine learning and deep learning are related.

Which statement is correct?

- A. Machine learning is the widest term, and AI is one part of it
- B. Deep learning is part of machine learning, which is part of AI
- C. AI and deep learning are separate fields that share no methods
- D. Deep learning is the widest term, and it includes all of AI

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AI is the widest term. ML is the part of AI that learns from data, and deep learning is the part of ML that uses many-layered neural networks. The other statements reverse this order or separate fields that belong together.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Agentic AI

A company wants a system that receives the goal "resolve this delivery complaint". The system must check the order, contact the courier, decide the next step from the reply and arrange a replacement, with little supervision.

Which term describes this system BEST?

- A. Computer vision
- B. Rule-based automation
- C. Supervised learning
- D. Agentic AI

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The system follows a goal, uses tools and chooses its next step from the results, which is agentic AI. Computer vision is about images. Rule-based automation follows a fixed path and doesn't decide from an open reply. Supervised learning is a way to train a model, not a system that acts.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Training and inferencing

A bank trained a model last month on past card payments. Today the model receives each new payment and returns the likelihood of fraud.

What is the model doing today?

- A. Inferencing
- B. Training
- C. Labelling
- D. Overfitting

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Inferencing means using a trained model on new data. Training happened last month, when the model learned from past payments. Labelling means adding the correct answers to data before training. Overfitting describes a model that memorised its training data.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Model fit

A model predicts almost every example in its training data correctly. When the team tests it with new data, most predictions are wrong.

Which term describes this problem?

- A. Underfitting
- B. Fairness
- C. Overfitting
- D. Inferencing

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The model memorised its training data and can't apply what it learned to new examples, which is overfitting. An underfitting model would be poor on the training data too. Fairness is about how groups of people are treated. Inferencing is the normal use of a model, not a problem.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** NLP and LLMs

A hotel group wants software that reads thousands of written guest reviews and reports whether each one is positive or negative.

Which field of AI does this task belong to?

- A. Computer vision
- B. Natural language processing
- C. Speech synthesis
- D. Reinforcement learning

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Finding the mood of written text is a natural language processing task. Computer vision works with images and video. Speech synthesis turns text into sound. Reinforcement learning is a way of training through rewards, not a field for understanding reviews.

</details>
