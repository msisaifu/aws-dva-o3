# Day 5: Ready-made AI services on AWS

**Domain:** Fundamentals of AI and ML (20%)

A ready-made AI service is a model that AWS has already trained and put behind an API. You send your data, and you get a result. You don't collect training data, choose an algorithm or run a server. The exam gives you a business need and asks which service fits.

## Objectives

- [ ] Say what goes into each of the eight AI services and what comes out
- [ ] Separate the pairs that the exam mixes up
- [ ] Chain two or three services to solve one problem
- [ ] Choose between a ready-made service, Amazon Bedrock and Amazon SageMaker AI
- [ ] Recognise services and features that are closed to new customers

## Core concepts

### The eight services

Look at the input and the output first. They usually give you the answer.

| Service | Input | Output | Typical use |
| --- | --- | --- | --- |
| **Amazon Transcribe** | Speech (audio) | Text | Call transcripts, subtitles |
| **Amazon Polly** | Text | Speech (audio) | Reading articles aloud, voice prompts |
| **Amazon Translate** | Text in one language | Text in another language | Websites and chats in many languages |
| **Amazon Comprehend** | Text | Sentiment, entities, key phrases, language, personal data | Sorting reviews and support messages |
| **Amazon Lex** | A user's speech or text | A conversation that leads to an action | Chatbots and phone menus |
| **Amazon Rekognition** | Images and video | Objects, scenes, faces, unsafe content, text in a scene | Photo search, content moderation |
| **Amazon Textract** | Scanned documents | Text, handwriting, forms, tables | Invoices, application forms |
| **Amazon Personalize** | Data about what users click, watch or buy | Recommendations and user segments | "Recommended for you" |

You pay for what you use, for example the seconds of audio or the amount of text.

### Language services

**Amazon Comprehend** uses natural language processing (NLP) to find meaning in text. For the message "My parcel to Sydney is late and I'm very disappointed", it can tell you that:

- the **sentiment** is negative. The other values are positive, neutral and mixed.
- "Sydney" is an **entity** of the type location.
- the **dominant language** is English.
- there is no name or address that counts as **personally identifiable information (PII)**.

You can also train it on your own examples, without ML skills. **Custom classification** sorts documents into your own categories. **Custom entity recognition** finds your own terms.

**Amazon Translate** changes the language of a text, and nothing else. It doesn't summarise or judge.

**Amazon Transcribe** does **automatic speech recognition (ASR)**. It works on a live stream or on files in Amazon S3. It can separate the speakers and remove personal data from the transcript. A custom vocabulary helps it with product names.

**Amazon Polly** does the reverse: **text-to-speech**, with several types of lifelike voices.

**Amazon Lex** builds a chatbot for voice and text. Three words describe a Lex bot:

- **Intent**: what the user wants, such as booking a table.
- **Slot**: a piece of information that the intent needs, such as the date.
- **Fulfilment**: the action at the end, often a Lambda function.

### Vision and documents

**Amazon Rekognition** answers "What is in this picture or video?" It finds objects, scenes and unsafe content. It can compare two faces, for example a selfie and a photo on file. With **Custom Labels**, it learns to find your own objects, such as your logo.

**Amazon Textract** answers "What does this document say?" It reads printed text and handwriting, and it keeps the structure: which value belongs to which form field, and which cell belongs to which table row. It has special operations for invoices, receipts and identity documents.

### Recommendations

**Amazon Personalize** learns from **interactions**: who clicked, watched or bought which item. So it needs your own data first, while Comprehend or Translate work at once. It returns recommendations in real time or in batches.

### Pairs that the exam mixes up

| Pair | How to tell them apart |
| --- | --- |
| Transcribe and Polly | Transcribe **writes down** what it hears. Polly **speaks** what it reads. |
| Textract and Rekognition | A **document** with fields and tables: Textract. A **scene** with objects or faces: Rekognition. Both can read text, but only Textract understands forms. |
| Lex and Comprehend | Lex **talks with** a user and collects information. Comprehend **analyses** text that already exists. |
| Translate and Comprehend | Comprehend can **detect** the language. Translate **changes** it. |

### Chains of services

One service often feeds the next. A call centre wants to know how happy its Japanese callers are, and its analysts read only English:

```flow
A recorded call in Japanese in Amazon S3
**Amazon Transcribe** turns speech into Japanese text
**Amazon Translate** turns it into English text
**Amazon Comprehend** finds the sentiment
A report shows the unhappy callers
```

In the exam, check that the option contains every step, in an order that works.

### How much control do you need?

| | Ready-made AI service | Amazon Bedrock | Amazon SageMaker AI |
| --- | --- | --- | --- |
| What you get | An API for one task | An API to many **foundation models** | A platform to build, train and deploy models |
| Best for | A common task, such as transcription | Creating text or images, open questions, many different tasks | Your own data and a special problem, with full control |
| You provide | Your input | A prompt, and perhaps your documents | Data, a training method and ML skills |
| Effort | Lowest | Low to medium | Highest |

Start on the left and move right only when you must. "No ML expertise" and "least effort" point to a ready-made service, if one does exactly this task. "Generate" or "draft" points to Bedrock. "Train our own model" points to SageMaker AI. Day 6 covers SageMaker AI, and Day 12 covers Bedrock's features.

### What is closed to new customers

All eight services are open to new customers (checked in December 2026), but some of their features aren't:

| Closed to new customers | What AWS suggests |
| --- | --- |
| Comprehend: topic modelling, event detection, prompt safety classification | Amazon Bedrock models, and Amazon Bedrock Guardrails for prompt safety |
| Rekognition: streaming video events, batch image content moderation | See the guides for each feature. Other moderation features stay open. |

Rekognition's **people pathing**, which followed a person through a video, ended in October 2025.

Older courses also teach **Amazon Kendra** (enterprise search), **Amazon Forecast** and **Amazon Fraud Detector**. All three are closed to new customers, and none is in the current exam guide's service list. Amazon Augmented AI (A2I), for human review of predictions, is closed to new customers too.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Convert recorded calls to text", "subtitles" | Amazon Transcribe |
| "Read the article aloud", "lifelike voice" | Amazon Polly |
| "Positive or negative reviews", "find entities" | Amazon Comprehend |
| "Chatbot", "intent", "slot", "voice menu" | Amazon Lex |
| "Extract fields from scanned forms", "invoices" | Amazon Textract |
| "Detect objects", "moderate images", "compare faces" | Amazon Rekognition |
| "Recommend products from past purchases" | Amazon Personalize |
| "Show the page in the visitor's language" | Amazon Translate |

- **Trap: Rekognition for invoices.** It can find words in a photo, but it doesn't return form fields and table cells. Textract does.
- **Trap: Lex for analysing reviews.** Nobody is having a conversation, so the job is for Comprehend.
- **Trap: SageMaker AI because it is powerful.** If a ready-made service does the task, training your own model costs time and money for nothing.
- **Trap: a chain with a missing step.** Comprehend works on text. If the input is audio, Transcribe must come first.

## Hands-on lab

Do the lab **`aif-ai-services`**. It uses the ready-made AI services on one customer message.

- [ ] Before you start, write down which service you expect for each step, and what its input and output are.
- [ ] Do Levels 1 to 3: translate the message, analyse it and hide the personal data. Look at the **confidence score** beside each result: how sure is the model?
- [ ] Do Levels 4 and 5: speech, and a picture with text. Compare what the response contains: only text, or also structure?
- [ ] Do Levels 6 and 7: one foundation model does the same work, and you choose. Say when the ready-made service is the better choice.
- [ ] Clean up as the lab describes.

Then match these needs to a service without looking at the tables:

| Need | Model answer |
| --- | --- |
| A museum wants an audio guide from its written texts | Polly |
| A bank wants the income figure from scanned payslips | Textract |
| A pizza shop wants customers to order by phone without staff | Lex |
| A dating app wants to block nude photos | Rekognition |
| A hotel wants to know if its reviews in one language are positive | Comprehend |
| A streaming site wants "More like this" for each viewer | Personalize |

## Flashcards

- Which service turns speech into text? :: Amazon Transcribe.
- Which service turns text into speech? :: Amazon Polly.
- Which service finds sentiment, entities and key phrases in text? :: Amazon Comprehend.
- Which service reads forms and tables in scanned documents? :: Amazon Textract.
- Which service finds objects, faces and unsafe content in images and video? :: Amazon Rekognition.
- What is an intent in Amazon Lex? :: What the user wants to do, such as booking a table.
- What is a slot in Amazon Lex? :: A piece of information that the intent needs, such as a date.
- What data does Amazon Personalize mainly learn from? :: Users' interactions with items, such as clicks and purchases.
- Which services analyse the sentiment of recorded calls? :: Transcribe first, then Comprehend.
- When do you choose SageMaker AI over a ready-made service? :: When no ready-made service fits, and you need your own model with full control.
- Which Comprehend features are closed to new customers? :: Topic modelling, event detection and prompt safety classification.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [Amazon Comprehend](https://docs.aws.amazon.com/comprehend/latest/dg/what-is.html)
- [Amazon Comprehend feature availability change](https://docs.aws.amazon.com/comprehend/latest/dg/comprehend-availability-change.html)
- [Amazon Translate](https://docs.aws.amazon.com/translate/latest/dg/what-is.html)
- [Amazon Transcribe](https://docs.aws.amazon.com/transcribe/latest/dg/what-is.html)
- [Amazon Polly](https://docs.aws.amazon.com/polly/latest/dg/what-is.html)
- [Amazon Lex V2](https://docs.aws.amazon.com/lexv2/latest/dg/what-is.html)
- [Amazon Rekognition](https://docs.aws.amazon.com/rekognition/latest/dg/what-is.html)
- [Amazon Textract](https://docs.aws.amazon.com/textract/latest/dg/what-is.html)
- [Amazon Personalize](https://docs.aws.amazon.com/personalize/latest/dg/what-is-personalize.html)
- [Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html)
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html)
- [AWS services in maintenance](https://docs.aws.amazon.com/general/latest/gr/maintenance_services.html)
- [AWS services in full shutdown](https://docs.aws.amazon.com/general/latest/gr/full_shutdown_services.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Document processing

An insurance company receives thousands of scanned claim forms. Staff type the policy number, the date and the amounts from a table into a database. The company wants to extract these fields and table values automatically, without training a model.

Which AWS service meets this requirement?

- A. Amazon Rekognition
- B. Amazon Comprehend
- C. Amazon Textract
- D. Amazon Transcribe

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Amazon Textract reads scanned documents and keeps the link between form fields, values and table cells. Amazon Rekognition can detect words in an image, but it doesn't return forms and tables. Amazon Comprehend analyses the meaning of text and doesn't extract form fields and table cells from scans. Amazon Transcribe works with audio.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Combining AI services

A call centre stores recordings of support calls in Amazon S3. The manager wants to know which calls had an unhappy customer.

Which combination of AWS services meets this requirement?

- A. Amazon Transcribe, then Amazon Comprehend
- B. Amazon Polly, then Amazon Comprehend
- C. Amazon Transcribe, then Amazon Translate
- D. Amazon Lex, then Amazon Personalize

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The audio must become text first, and then sentiment analysis shows how the customer felt. Amazon Polly creates audio and can't transcribe it. Amazon Translate changes the language, but it doesn't find sentiment. Amazon Lex holds live conversations, and Amazon Personalize recommends items.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Conversational interfaces

A dental clinic wants patients to book appointments by typing or speaking. The solution must ask for the date and the type of treatment, and then save the booking.

Which AWS service should the clinic use as the core of the solution?

- A. Amazon Comprehend
- B. Amazon Polly
- C. Amazon Transcribe
- D. Amazon Lex

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Lex manages a conversation in voice or text. The booking is an intent, and the date and treatment are slots. Amazon Comprehend analyses existing text but doesn't lead a dialogue. Amazon Polly only speaks, and Amazon Transcribe only writes down speech.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing the level of control

A small online shop has no data scientists. It wants to show each visitor products based on what similar visitors clicked and bought.

Which solution meets this requirement with the LEAST development effort?

- A. Train a custom recommendation model with Amazon SageMaker AI
- B. Import the interaction data into Amazon Personalize
- C. Detect the objects in product photos with Amazon Rekognition
- D. Pre-train a foundation model on the shop's product catalogue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Amazon Personalize is a managed service for recommendations from interaction data, and it needs no ML expertise. A custom model in SageMaker AI is possible, but takes much more work and skill. Object detection says what is in a photo, not what a visitor likes. Pre-training a foundation model is the most expensive choice, and a catalogue holds no behaviour data.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Speech and language services

A news website wants to offer its English articles as spoken audio in Spanish. The articles are stored as text.

Which TWO AWS services should the website use? (Select TWO.)

- A. Amazon Transcribe
- B. Amazon Translate
- C. Amazon Lex
- D. Amazon Textract
- E. Amazon Polly

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Amazon Translate turns the English text into Spanish text, and Amazon Polly reads it aloud. Amazon Transcribe works in the other direction, from speech to text. Amazon Lex is for conversations. Amazon Textract isn't needed, because the articles are already text.

</details>
