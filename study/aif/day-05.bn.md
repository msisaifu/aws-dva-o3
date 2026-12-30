# দিন 5: AWS-এর তৈরি AI service

**Domain:** Fundamentals of AI and ML (20%)

তৈরি AI service মানে এমন একটি model, যা AWS আগেই train করে একটি API-র পেছনে রেখেছে। আপনি ডেটা পাঠান, ফলাফল পান। Training data জোগাড় করা, algorithm বাছা বা server চালানো, কিছুই আপনাকে করতে হয় না। পরীক্ষায় একটি ব্যবসায়িক প্রয়োজন দেওয়া থাকে, আর জানতে চাওয়া হয় কোন service মানায়।

## Objectives

- [ ] আটটি AI service-এর প্রতিটিতে কী যায় আর কী বের হয়, তা বলা
- [ ] পরীক্ষায় যে জোড়াগুলো গুলিয়ে যায়, সেগুলো আলাদা করা
- [ ] একটি সমস্যার সমাধানে দুই বা তিনটি service পরপর জোড়া
- [ ] তৈরি service, Amazon Bedrock ও Amazon SageMaker AI-এর মধ্যে বেছে নেওয়া
- [ ] নতুন গ্রাহকের জন্য বন্ধ service ও feature চেনা

## Core concepts

### আটটি service

আগে input ও output দেখুন। সাধারণত সেখানেই উত্তর থাকে।

| Service | Input | Output | সাধারণ ব্যবহার |
| --- | --- | --- | --- |
| **Amazon Transcribe** | কথা (audio) | Text | Call-এর transcript, subtitle |
| **Amazon Polly** | Text | কথা (audio) | লেখা পড়ে শোনানো, voice prompt |
| **Amazon Translate** | এক ভাষার text | অন্য ভাষার text | বহু ভাষার website ও chat |
| **Amazon Comprehend** | Text | Sentiment, entity, key phrase, ভাষা, ব্যক্তিগত ডেটা | Review ও support message বাছাই |
| **Amazon Lex** | User-এর কথা বা text | এমন কথোপকথন, যার শেষে একটি কাজ হয় | Chatbot ও ফোনের menu |
| **Amazon Rekognition** | ছবি ও video | বস্তু, দৃশ্য, মুখ, অনিরাপদ content, দৃশ্যের লেখা | ছবি খোঁজা, content moderation |
| **Amazon Textract** | Scan করা document | Text, হাতের লেখা, form, table | Invoice, আবেদনপত্র |
| **Amazon Personalize** | User কী click করে, দেখে বা কেনে তার ডেটা | Recommendation ও user segment | "Recommended for you" |

যতটুকু ব্যবহার করবেন ততটুকুর দাম দেবেন, যেমন audio-র সেকেন্ড বা text-এর পরিমাণ অনুযায়ী।

### ভাষার service

**Amazon Comprehend** natural language processing (NLP) দিয়ে text-এর অর্থ বের করে। "My parcel to Sydney is late and I'm very disappointed" message-টি থেকে এটি বলতে পারে:

- **sentiment** negative। অন্য মানগুলো হলো positive, neutral ও mixed।
- "Sydney" একটি **entity**, যার ধরন location।
- **প্রধান ভাষা** English।
- **personally identifiable information (PII)** হিসেবে ধরা যায় এমন কোনো নাম বা ঠিকানা নেই।

ML-এর দক্ষতা ছাড়াই নিজের উদাহরণ দিয়েও একে train করা যায়। **Custom classification** document-কে আপনার নিজের category-তে ভাগ করে। **Custom entity recognition** আপনার নিজের শব্দ খুঁজে বের করে।

**Amazon Translate** text-এর ভাষা বদলায়, আর কিছু করে না। এটি সারাংশ লেখে না, বিচারও করে না।

**Amazon Transcribe** করে **automatic speech recognition (ASR)**। এটি live stream-এ বা Amazon S3-র file-এ কাজ করে। এটি বক্তাদের আলাদা করতে পারে, আর transcript থেকে ব্যক্তিগত ডেটা সরাতে পারে। Product-এর নাম চিনতে custom vocabulary সাহায্য করে।

**Amazon Polly** করে উল্টোটা: **text-to-speech**, কয়েক ধরনের জীবন্ত কণ্ঠে।

**Amazon Lex** দিয়ে voice ও text-এর chatbot বানানো হয়। তিনটি শব্দে একটি Lex bot বোঝা যায়:

- **Intent**: user যা চায়, যেমন table book করা।
- **Slot**: intent-এর জন্য দরকারি একটি তথ্য, যেমন তারিখ।
- **Fulfilment**: শেষের কাজটি, প্রায়ই একটি Lambda function।

### ছবি ও document

**Amazon Rekognition** উত্তর দেয় "এই ছবি বা video-তে কী আছে?" এটি বস্তু, দৃশ্য ও অনিরাপদ content খুঁজে পায়। দুটি মুখ তুলনাও করতে পারে, যেমন একটি selfie আর জমা রাখা একটি ছবি। **Custom Labels** দিয়ে এটি আপনার নিজের বস্তু চিনতে শেখে, যেমন আপনার logo।

**Amazon Textract** উত্তর দেয় "এই document-এ কী লেখা আছে?" এটি ছাপা লেখা ও হাতের লেখা পড়ে, আর কাঠামো ধরে রাখে: কোন মান form-এর কোন ঘরের, আর কোন cell table-এর কোন row-র। Invoice, receipt ও পরিচয়পত্রের জন্য এর আলাদা operation আছে।

### Recommendation

**Amazon Personalize** শেখে **interaction** থেকে: কে কোন item click করেছে, দেখেছে বা কিনেছে। তাই এর আগে আপনার নিজের ডেটা লাগে, যেখানে Comprehend বা Translate সঙ্গে সঙ্গেই কাজ করে। এটি real time-এ বা batch-এ recommendation দেয়।

### পরীক্ষায় যে জোড়াগুলো গুলিয়ে যায়

| জোড়া | কীভাবে আলাদা করবেন |
| --- | --- |
| Transcribe ও Polly | Transcribe যা শোনে তা **লেখে**। Polly যা পড়ে তা **বলে**। |
| Textract ও Rekognition | ঘর ও table-সহ **document**: Textract। বস্তু বা মুখ-সহ **দৃশ্য**: Rekognition। দুটিই লেখা পড়তে পারে, কিন্তু form বোঝে শুধু Textract। |
| Lex ও Comprehend | Lex user-এর সঙ্গে **কথা বলে** আর তথ্য নেয়। Comprehend আগে থেকে থাকা text **বিশ্লেষণ করে**। |
| Translate ও Comprehend | Comprehend ভাষা **শনাক্ত** করতে পারে। Translate ভাষা **বদলায়**। |

### পরপর কয়েকটি service

প্রায়ই একটি service-এর ফল পরেরটিতে যায়। একটি call centre জানতে চায় তার জাপানি গ্রাহকেরা কতটা খুশি, আর তার analyst-রা শুধু English পড়েন:

```flow
Amazon S3-তে জাপানি ভাষার একটি recorded call
**Amazon Transcribe** কথাকে জাপানি text-এ বদলায়
**Amazon Translate** সেটিকে English text করে
**Amazon Comprehend** sentiment বের করে
Report-এ অখুশি গ্রাহকদের দেখা যায়
```

পরীক্ষায় দেখুন option-টিতে সব ধাপ আছে কি না, আর ক্রমটি কাজ করবে কি না।

### কতটা নিয়ন্ত্রণ দরকার?

| | তৈরি AI service | Amazon Bedrock | Amazon SageMaker AI |
| --- | --- | --- | --- |
| যা পান | একটি কাজের জন্য একটি API | অনেক **foundation model**-এর জন্য একটি API | Model তৈরি, train ও deploy করার platform |
| যেখানে সেরা | সাধারণ কাজ, যেমন transcription | Text বা ছবি তৈরি, খোলা প্রশ্ন, নানা রকম কাজ | নিজের ডেটা ও বিশেষ সমস্যা, পূর্ণ নিয়ন্ত্রণসহ |
| আপনি যা দেন | আপনার input | একটি prompt, হয়তো আপনার document-ও | ডেটা, training-এর পদ্ধতি ও ML দক্ষতা |
| পরিশ্রম | সবচেয়ে কম | কম থেকে মাঝারি | সবচেয়ে বেশি |

বাঁ দিক থেকে শুরু করুন, বাধ্য হলে তবেই ডানে যান। "No ML expertise" ও "least effort" তৈরি service-এর দিকে ইঙ্গিত করে, যদি ঠিক এই কাজের জন্য একটি থাকে। "Generate" বা "draft" বলে Bedrock। "Train our own model" বলে SageMaker AI। SageMaker AI আছে দিন 6-এ, আর Bedrock-এর feature দিন 12-তে।

### নতুন গ্রাহকের জন্য যা বন্ধ

আটটি service-ই নতুন গ্রাহকের জন্য খোলা (ডিসেম্বর 2026-এ যাচাই করা), কিন্তু এদের কিছু feature নয়:

| নতুন গ্রাহকের জন্য বন্ধ | AWS যা পরামর্শ দেয় |
| --- | --- |
| Comprehend: topic modelling, event detection, prompt safety classification | Amazon Bedrock-এর model, আর prompt safety-র জন্য Amazon Bedrock Guardrails |
| Rekognition: streaming video event, batch image content moderation | প্রতিটি feature-এর guide দেখুন। Moderation-এর অন্য feature খোলা আছে। |

Rekognition-এর **people pathing** video-তে একজন মানুষকে অনুসরণ করত। এটি অক্টোবর 2025-এ শেষ হয়ে গেছে।

পুরোনো course-এ **Amazon Kendra** (enterprise search), **Amazon Forecast** ও **Amazon Fraud Detector**-ও শেখানো হয়। তিনটিই নতুন গ্রাহকের জন্য বন্ধ, আর একটিও বর্তমান exam guide-এর service তালিকায় নেই। মানুষ দিয়ে prediction যাচাইয়ের Amazon Augmented AI (A2I)-ও নতুন গ্রাহকের জন্য বন্ধ।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Convert recorded calls to text", "subtitles" | Amazon Transcribe |
| "Read the article aloud", "lifelike voice" | Amazon Polly |
| "Positive or negative reviews", "find entities" | Amazon Comprehend |
| "Chatbot", "intent", "slot", "voice menu" | Amazon Lex |
| "Extract fields from scanned forms", "invoices" | Amazon Textract |
| "Detect objects", "moderate images", "compare faces" | Amazon Rekognition |
| "Recommend products from past purchases" | Amazon Personalize |
| "Show the page in the visitor's language" | Amazon Translate |

- **ফাঁদ: invoice-এর জন্য Rekognition।** এটি ছবিতে শব্দ খুঁজে পায়, কিন্তু form-এর ঘর ও table-এর cell ফেরত দেয় না। Textract দেয়।
- **ফাঁদ: review বিশ্লেষণে Lex।** এখানে কেউ কথোপকথন করছে না, তাই কাজটি Comprehend-এর।
- **ফাঁদ: শক্তিশালী বলে SageMaker AI।** তৈরি service কাজটি করতে পারলে নিজের model train করা মানে অকারণে সময় ও টাকা খরচ।
- **ফাঁদ: মাঝের একটি ধাপ নেই।** Comprehend কাজ করে text নিয়ে। Input audio হলে আগে Transcribe লাগবে।

## Hands-on lab

**`aif-ai-services`** lab-টি করুন। এতে একটি গ্রাহক-message-এর ওপর তৈরি AI service ব্যবহার করা হয়।

- [ ] শুরুর আগে লিখুন প্রতিটি ধাপে কোন service আশা করছেন, আর তার input ও output কী।
- [ ] Level 1 থেকে 3 করুন: message অনুবাদ করুন, বিশ্লেষণ করুন, আর ব্যক্তিগত ডেটা আড়াল করুন। প্রতিটি ফলাফলের পাশের **confidence score** দেখুন: model কতটা নিশ্চিত?
- [ ] Level 4 ও 5 করুন: কথা, আর লেখাসহ একটি ছবি। Response-এ কী আছে তুলনা করুন: শুধু text, নাকি কাঠামোও?
- [ ] Level 6 ও 7 করুন: একটি foundation model একই কাজ করে, আর আপনি বেছে নেন। কখন তৈরি service-ই ভালো পছন্দ, তা বলুন।
- [ ] Lab-এ যেভাবে বলা আছে, সেভাবে পরিষ্কার করুন।

তারপর table না দেখে এই প্রয়োজনগুলোর সঙ্গে service মেলান:

| প্রয়োজন | নমুনা উত্তর |
| --- | --- |
| একটি museum তার লেখা থেকে audio guide চায় | Polly |
| একটি bank scan করা payslip থেকে আয়ের অঙ্ক চায় | Textract |
| একটি pizza-র দোকান চায় গ্রাহক কর্মী ছাড়াই ফোনে order দিক | Lex |
| একটি dating app নগ্ন ছবি আটকাতে চায় | Rekognition |
| একটি hotel জানতে চায় তার এক ভাষার review-গুলো positive কি না | Comprehend |
| একটি streaming site প্রতিটি দর্শকের জন্য "More like this" চায় | Personalize |

## Flashcards

- কোন service কথাকে text করে? :: Amazon Transcribe।
- কোন service text-কে কথা করে? :: Amazon Polly।
- কোন service text-এ sentiment, entity ও key phrase খুঁজে পায়? :: Amazon Comprehend।
- কোন service scan করা document-এর form ও table পড়ে? :: Amazon Textract।
- কোন service ছবি ও video-তে বস্তু, মুখ ও অনিরাপদ content খুঁজে পায়? :: Amazon Rekognition।
- Amazon Lex-এ intent কী? :: User যা করতে চায়, যেমন table book করা।
- Amazon Lex-এ slot কী? :: Intent-এর জন্য দরকারি একটি তথ্য, যেমন তারিখ।
- Amazon Personalize প্রধানত কোন ডেটা থেকে শেখে? :: Item-এর সঙ্গে user-এর interaction, যেমন click ও কেনাকাটা।
- Recorded call-এর sentiment বের করতে কোন কোন service লাগে? :: আগে Transcribe, তারপর Comprehend।
- তৈরি service-এর বদলে কখন SageMaker AI বাছবেন? :: যখন কোনো তৈরি service মানায় না, আর পূর্ণ নিয়ন্ত্রণসহ নিজের model দরকার।
- Comprehend-এর কোন feature-গুলো নতুন গ্রাহকের জন্য বন্ধ? :: Topic modelling, event detection ও prompt safety classification।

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

একটি insurance company হাজার হাজার scan করা claim form পায়। কর্মীরা policy number, তারিখ ও একটি table-এর টাকার অঙ্ক database-এ টাইপ করেন। Company চায় কোনো model train না করে এই ঘর ও table-এর মানগুলো নিজে থেকে বের হোক।

কোন AWS service এই প্রয়োজন মেটায়?

- A. Amazon Rekognition
- B. Amazon Comprehend
- C. Amazon Textract
- D. Amazon Transcribe

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Amazon Textract scan করা document পড়ে, আর form-এর ঘর, মান ও table-এর cell-এর সম্পর্ক ধরে রাখে। Amazon Rekognition ছবিতে শব্দ শনাক্ত করতে পারে, কিন্তু form ও table ফেরত দেয় না। Amazon Comprehend text-এর অর্থ বিশ্লেষণ করে, scan থেকে form-এর ঘর ও table-এর cell বের করে না। Amazon Transcribe কাজ করে audio নিয়ে।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Combining AI services

একটি call centre support call-এর recording Amazon S3-তে রাখে। Manager জানতে চান কোন কোন call-এ গ্রাহক অখুশি ছিলেন।

কোন AWS service-গুলো একসঙ্গে এই প্রয়োজন মেটায়?

- A. Amazon Transcribe, তারপর Amazon Comprehend
- B. Amazon Polly, তারপর Amazon Comprehend
- C. Amazon Transcribe, তারপর Amazon Translate
- D. Amazon Lex, তারপর Amazon Personalize

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** আগে audio-কে text করতে হবে, তারপর sentiment analysis দেখাবে গ্রাহকের কেমন লেগেছে। Amazon Polly audio তৈরি করে, transcript করতে পারে না। Amazon Translate ভাষা বদলায়, কিন্তু sentiment বের করে না। Amazon Lex live কথোপকথন চালায়, আর Amazon Personalize item recommend করে।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Conversational interfaces

একটি dental clinic চায় রোগীরা লিখে বা বলে appointment নিক। সমাধানটিকে তারিখ ও চিকিৎসার ধরন জিজ্ঞেস করতে হবে, তারপর booking সেভ করতে হবে।

সমাধানের মূল অংশ হিসেবে clinic কোন AWS service ব্যবহার করবে?

- A. Amazon Comprehend
- B. Amazon Polly
- C. Amazon Transcribe
- D. Amazon Lex

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Lex voice বা text-এ কথোপকথন চালায়। Booking হলো intent, আর তারিখ ও চিকিৎসা হলো slot। Amazon Comprehend আগে থেকে থাকা text বিশ্লেষণ করে, কথোপকথন চালায় না। Amazon Polly শুধু বলে, আর Amazon Transcribe শুধু কথা লিখে রাখে।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing the level of control

একটি ছোট online দোকানে কোনো data scientist নেই। একই রকম visitor-রা যা click করেছে ও কিনেছে, তার ভিত্তিতে দোকানটি প্রতিটি visitor-কে product দেখাতে চায়।

সবচেয়ে কম (LEAST) development পরিশ্রমে কোন সমাধান এই প্রয়োজন মেটায়?

- A. Amazon SageMaker AI দিয়ে নিজস্ব recommendation model train করা
- B. Interaction-এর ডেটা Amazon Personalize-এ import করা
- C. Amazon Rekognition দিয়ে product-এর ছবির বস্তু শনাক্ত করা
- D. দোকানের product catalogue দিয়ে একটি foundation model pre-train করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Amazon Personalize হলো interaction-এর ডেটা থেকে recommendation দেওয়ার managed service, আর এতে ML দক্ষতা লাগে না। SageMaker AI-তে নিজস্ব model সম্ভব, কিন্তু কাজ ও দক্ষতা অনেক বেশি লাগে। Object detection বলে ছবিতে কী আছে, visitor কী পছন্দ করে তা নয়। Foundation model pre-train করা সবচেয়ে দামি পথ, আর catalogue-এ আচরণের কোনো ডেটা থাকে না।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Speech and language services

একটি news website তার English article-গুলো Spanish ভাষায় audio হিসেবে শোনাতে চায়। Article-গুলো text হিসেবে রাখা আছে।

Website-টির কোন দুটি (TWO) AWS service ব্যবহার করা উচিত? (Select TWO.)

- A. Amazon Transcribe
- B. Amazon Translate
- C. Amazon Lex
- D. Amazon Textract
- E. Amazon Polly

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Amazon Translate English text-কে Spanish text করে, আর Amazon Polly তা পড়ে শোনায়। Amazon Transcribe কাজ করে উল্টো দিকে, কথা থেকে text। Amazon Lex কথোপকথনের জন্য। Amazon Textract লাগবে না, কারণ article-গুলো আগেই text।

</details>
