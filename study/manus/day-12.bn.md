# দিন 12: Developer-দের জন্য VPC ও private connectivity

**Domain:** Security (26%)

Developer-রা কদাচিৎ network design করেন, আর পরীক্ষাও তা চায় না। পরীক্ষা জানতে চায় VPC-তে থাকা একটি function কেন হঠাৎ timeout হয়, আর internet ছাড়া কীভাবে একটি AWS service-এ পৌঁছানো যায়। দুটিই একটি প্রশ্নে এসে দাঁড়ায়: packet কোন পথে যায়?

## Objectives

- [ ] একটি subnet কেন public বা private হয়, ব্যাখ্যা করা
- [ ] Security group ও network ACL তুলনা করা
- [ ] Lambda function VPC-তে গেলে কী বদলায়, বলা
- [ ] Gateway endpoint, interface endpoint ও NAT gateway-র মধ্যে বেছে নেওয়া
- [ ] Function থেকে DynamoDB, S3, Secrets Manager ও Amazon Bedrock পর্যন্ত পথ অনুসরণ করা

## Core concepts

### Subnet ও route

**VPC** হলো একটি Region-এ আপনার private network। **Subnet** হলো একটি Availability Zone-এ তার একটি অংশ। **Route table** ঠিক করে traffic এরপর কোথায় যাবে।

| | Public subnet | Private subnet |
| --- | --- | --- |
| Internet-এর route | একটি **internet gateway**-র দিকে | নেই, বা একটি **NAT gateway**-র মাধ্যমে |
| Internet থেকে পৌঁছানো যায় | হ্যাঁ, যদি resource-এর public IP address থাকে এবং তার security group অনুমতি দেয় | না |
| সাধারণত যা থাকে | Load balancer, NAT gateway | Function, container, database |

পার্থক্য গড়ে দেয় route, নাম নয়। **NAT gateway** একটি public subnet-এ থাকে, আর private resource-কে **বাইরের দিকে** connection খুলতে দেয়, উল্টোটা কখনো নয়। এর খরচ হয় ঘণ্টা ও gigabyte হিসেবে।

### Security group ও network ACL

| | Security group | Network ACL |
| --- | --- | --- |
| যা সুরক্ষিত রাখে | একটি network interface: instance, function, database | পুরো একটি subnet |
| State | **Stateful**: উত্তর নিজে নিজেই অনুমোদিত | **Stateless**: উত্তরের অনুমতি নিজে দিতে হয় |
| Rule | শুধু allow | Allow ও **deny** |
| ক্রম | সব rule একসঙ্গে | সবচেয়ে ছোট নম্বর আগে, আর প্রথম মিলটিই চূড়ান্ত |
| যে কাজে লাগে | কে কার সঙ্গে কথা বলবে, তা বলা | একটি address range আটকানো |

Security group-এর source হিসেবে **অন্য একটি security group** দেওয়া যায়। Database-এর জন্য function-এর security group থেকে port 5432 অনুমোদন করুন। Address বদলালেও এটি কাজ করে।

### VPC-তে Lambda

Default-এ function চলে AWS-এর নিজের network-এ। সেখান থেকে internet ও public AWS endpoint-এ পৌঁছানো যায়, কিন্তু আপনার VPC-র private resource-এ **নয়**।

Function-কে আপনার VPC-তে যুক্ত করলে:

- আপনার বেছে নেওয়া subnet-এ Lambda network interface তৈরি করে। Role-এর `ec2:CreateNetworkInterface` ও সংশ্লিষ্ট permission লাগে, যা **`AWSLambdaVPCAccessExecutionRole`**-এ আছে।
- Function এখন private resource-এ পৌঁছাতে পারে, যেমন একটি RDS database।
- এর সব traffic **আপনার** route মেনে চলে। NAT gateway না থাকলে এটি **internet access হারায়**।
- **Public subnet-এ রাখলেও লাভ নেই**: function কখনো public IP address পায় না।

```flow
Function-এর কি আপনার VPC-র কোনো **private resource** লাগে?
না: যুক্ত করবেন না | হ্যাঁ: অন্তত 2টি Availability Zone-এর **private subnet**-এ যুক্ত করুন
এটি কি AWS service-ও call করে?
S3 বা DynamoDB: **gateway endpoint** | অন্যগুলো: **interface endpoint**
এটি কি internet-এর কোনো API call করে?
হ্যাঁ: **NAT gateway** | না: কাজ শেষ
```

### VPC endpoint

VPC endpoint হলো একটি AWS service-এ যাওয়ার private দরজা। Internet gateway, NAT gateway বা public address, কিছুই লাগে না।

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| Service | **শুধু S3 ও DynamoDB** | বেশির ভাগ service, S3 ও DynamoDB-সহ |
| যেভাবে কাজ করে | Route table-এ একটি entry | Private IP address-সহ একটি network interface, **AWS PrivateLink** দিয়ে |
| Security group | Endpoint-এ নেই | আছে: caller-দের থেকে HTTPS (443) অনুমোদন করুন |
| খরচ | বাড়তি খরচ নেই | প্রতি ঘণ্টা ও gigabyte হিসেবে |
| On-premises বা peered VPC থেকে | না | হ্যাঁ |

- **Private DNS** থাকলে service-এর সাধারণ নামই interface endpoint-এ নিয়ে যায়, তাই আপনার code বদলায় না। VPC-তে DNS hostnames ও DNS resolution চালু থাকতে হয়।
- **Endpoint policy** ঠিক করে endpoint দিয়ে কী যেতে পারবে। এটি IAM-এর সঙ্গে যোগ হয়, তার বদলি নয়।
- `aws:SourceVpce` condition দিয়ে একটি bucket policy শুধু আপনার endpoint হয়ে আসা request নেয়।

**PrivateLink** আপনার নিজের service-এর জন্যও কাজ করে: সামনে একটি Network Load Balancer রাখুন, আর অন্য VPC-গুলো peering ছাড়াই যুক্ত হতে পারে, তাদের address মিলে গেলেও।

### পরিচিত service-এর পথ

| Function যা call করে | সবচেয়ে ভালো private পথ | মনে রাখুন |
| --- | --- | --- |
| DynamoDB | Gateway endpoint | Function-এর subnet-এর route table-এ যোগ করুন |
| S3 | Gateway endpoint | Bucket-এর সঙ্গে একই Region |
| Secrets Manager | Interface endpoint `secretsmanager` | এর security group-এ 443 অনুমোদিত থাকতে হবে |
| Amazon Bedrock | Interface endpoint `bedrock-runtime` | শুধু `bedrock` হলো model পরিচালনার জন্য, call করার জন্য নয় |
| Internet-এর একটি payment API | NAT gateway | Endpoint এখানে কাজে আসে না |

### Public পথের চেয়ে endpoint কখন ভালো?

Public AWS endpoint-এ traffic এমনিতেই TLS দিয়ে encrypted থাকে। VPC endpoint বেছে নিন যখন:

- নিয়ম বলে traffic public internet দিয়ে যেতে পারবে না
- Resource private subnet-এ আছে, আর NAT gateway লাগত শুধু AWS service-এ পৌঁছাতে
- S3 বা DynamoDB-তে অনেক ডেটা যায়, কারণ gateway endpoint NAT gateway-র প্রতি gigabyte-এর খরচ বাঁচায়
- বাড়তি নিয়ন্ত্রণ হিসেবে endpoint policy বা `aws:SourceVpce` চান

Function যদি VPC-তে না থাকে এবং private traffic-এর কোনো নিয়ম না থাকে, তাহলে IAM ও TLS-ই যথেষ্ট।

### Timeout-এর কারণ খোঁজা

Network-এর পথ বন্ধ থাকলে দেখা যায় **timeout**। Permission না থাকলে দেখা যায় **`AccessDenied`**। এতেই বোঝা যায় আগে কোথায় দেখবেন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Function lost internet access after joining the VPC" | NAT gateway |
| "Reach S3 privately, at the lowest cost" | Gateway endpoint |
| "Reach Secrets Manager without the internet" | Interface endpoint (PrivateLink) |
| "Block one IP address" | Network ACL, কারণ security group deny করতে পারে না |
| "Connection times out" | Route, security group বা endpoint নেই |
| "Bucket accessible only from the VPC" | `aws:SourceVpce`-সহ bucket policy |

- **ফাঁদ: internet access-এর জন্য function-কে public subnet-এ রাখা।** এটি public IP address পায় না।
- **ফাঁদ: নিরাপত্তার জন্য প্রতিটি function VPC-তে যুক্ত করা।** শুধু private resource-এ পৌঁছাতে হলে করুন।
- **ফাঁদ: gateway endpoint on-premises থেকে কাজ করে।** করে না। Interface endpoint ব্যবহার করুন।
- **ফাঁদ: endpoint permission দেয়।** Role-এর IAM policy তবুও লাগে।

## Hands-on lab

**Interface endpoint-এর খরচ হয় প্রতি ঘণ্টা** ও Availability Zone হিসেবে। একই দিনে মুছে ফেলুন। Gateway endpoint-এর বাড়তি খরচ নেই।

- [ ] কাগজে একটি private subnet-এ একটি function আঁকুন। DynamoDB, S3 ও Secrets Manager পর্যন্ত পথ যোগ করুন। প্রতিটি route, endpoint ও security group চিহ্নিত করুন।
- [ ] একটি ছোট test function এমন VPC-র দুটি subnet-এ যুক্ত করুন যেখানে NAT gateway **নেই**। Function একটি DynamoDB table-এর তালিকা দেখবে ও একটি secret পড়বে, timeout 10 সেকেন্ড। এর role-এ `AWSLambdaVPCAccessExecutionRole` যোগ করুন।
- [ ] Invoke করুন। প্রথম call ঝুলে থাকে, যতক্ষণ না function timeout হয়।
- [ ] নিজের ID দিয়ে DynamoDB-র জন্য একটি gateway endpoint যোগ করুন:

```bash
aws ec2 create-vpc-endpoint --vpc-id vpc-EXAMPLE \
  --vpc-endpoint-type Gateway \
  --service-name com.amazonaws.ap-southeast-2.dynamodb \
  --route-table-ids rtb-EXAMPLE
```

- [ ] আবার invoke করুন। DynamoDB উত্তর দেয়, আর Secrets Manager এখনো timeout হয়।
- [ ] একটি interface endpoint যোগ করুন। Security group-কে function-এর security group থেকে port 443 অনুমোদন করতে হবে:

```bash
aws ec2 create-vpc-endpoint --vpc-id vpc-EXAMPLE \
  --vpc-endpoint-type Interface \
  --service-name com.amazonaws.ap-southeast-2.secretsmanager \
  --subnet-ids subnet-EXAMPLE --security-group-ids sg-EXAMPLE \
  --private-dns-enabled
```

- [ ] আরেকবার invoke করুন। দুটি call-ই কাজ করে, আর code একবারও বদলায়নি।
- [ ] তিনটি বাক্য লিখুন: কখন endpoint, কখন NAT gateway, আর কখন কোনো VPC-ই নয়?
- [ ] পরিষ্কার করুন: **আগে দুটি endpoint মুছুন**, তারপর function, তার role, log group, test table ও secret। Lambda কয়েক মিনিট পরে তার network interface সরায়। এরপর security group মুছুন।

## Flashcards

- একটি subnet কেন public হয়? :: Internet gateway-র দিকে route থাকলে।
- Security group stateful নাকি stateless? :: Stateful। উত্তর নিজে নিজেই অনুমোদিত হয়।
- Network ACL এমন কী পারে যা security group পারে না? :: Traffic deny করতে।
- VPC-তে যুক্ত করলে function কী হারায়? :: Internet access, যদি না NAT gateway থাকে।
- Public subnet কি function-কে internet access দেয়? :: না। Function public IP address পায় না।
- কোন কোন service-এর gateway endpoint আছে? :: Amazon S3 ও Amazon DynamoDB।
- Gateway endpoint-এর খরচ কত? :: বাড়তি কোনো খরচ নেই।
- Interface endpoint-এর পেছনে কোন প্রযুক্তি? :: AWS PrivateLink।
- Interface endpoint-এর security group-এ কোন port অনুমোদন করতে হয়? :: 443, caller-দের থেকে।
- Amazon Bedrock-এর model call করতে কোন endpoint লাগে? :: `bedrock-runtime`
- `AccessDenied` নয়, বরং timeout সাধারণত কেন হয়? :: Network-এর পথ বন্ধ থাকলে।
- কোন condition একটি bucket-কে একটি VPC endpoint-এ সীমিত রাখে? :: `aws:SourceVpce`

## Sources

- [Lambda in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Internet access for functions in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html)
- [Network ACL basics](https://docs.aws.amazon.com/vpc/latest/userguide/nacl-basics.html)
- [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)
- [Gateway endpoints for DynamoDB](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [Interface endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)
- [Endpoint policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
- [VPC endpoints for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a VPC

একজন developer একটি Amazon RDS database-এ পৌঁছাতে একটি Lambda function VPC-তে যুক্ত করেন। Database call কাজ করে, কিন্তু একটি public payment API-র call এখন timeout হয়। Function আছে private subnet-এ, যার route table-এ শুধু local route আছে।

Developer-এর কী করা উচিত?

- A. Function-কে একটি public subnet-এ সরানো
- B. Private subnet-এ internet gateway-র route যোগ করা
- C. একটি public subnet-এ NAT gateway যোগ করে private subnet-এর route সেদিকে দেওয়া
- D. Payment API-র জন্য একটি interface VPC endpoint যোগ করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** NAT gateway private resource-কে বাইরে যাওয়ার পথ দেয়। Function public IP address পায় না, তাই public subnet বা সরাসরি internet gateway-র route কাজে আসে না। Interface endpoint নিয়ে যায় AWS service-এ এবং PrivateLink দিয়ে দেওয়া service-এ, internet-এর যেকোনো API-তে নয়।

</details>

## Question 2

**Domain:** Security
**Topic:** VPC endpoints

Private subnet-এর একটি function প্রতি মাসে NAT gateway দিয়ে কয়েক terabyte ডেটা Amazon S3-তে পাঠায়। নতুন নিয়ম বলে, এই traffic public internet ব্যবহার করতে পারবে না। Bucket একই Region-এ আছে।

কোন সমাধান সবচেয়ে কম (LOWEST) খরচে নিয়মটি মানে?

- A. Subnet-এর route table-এ S3-র জন্য একটি gateway endpoint
- B. প্রতিটি subnet-এ S3-র জন্য একটি interface endpoint
- C. আরেকটি Availability Zone-এ দ্বিতীয় একটি NAT gateway
- D. Bucket-এ S3 Transfer Acceleration

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Gateway endpoint-এর বাড়তি খরচ নেই, আর এই ডেটার জন্য NAT gateway-র খরচও থাকে না। Interface endpoint-ও private হতো, কিন্তু তার খরচ হয় প্রতি ঘণ্টা ও gigabyte হিসেবে। আরেকটি NAT gateway খরচ বাড়ায়। Transfer Acceleration public edge location ব্যবহার করে।

</details>

## Question 3

**Domain:** Security
**Topic:** Interface endpoints

Private subnet-এর একটি container-কে AWS Secrets Manager থেকে একটি secret পড়তে হবে। Developer private DNS-সহ একটি interface endpoint তৈরি করেছেন। IAM policy ঠিক আছে, কিন্তু প্রতিটি request timeout হয়।

সবচেয়ে সম্ভাব্য (MOST) কারণ কী?

- A. Secret-টি customer managed KMS key ব্যবহার করে
- B. Subnet-এর route table-এ endpoint-এর কোনো entry নেই
- C. Secret-টি অন্য Region-এ কপি করতে হবে
- D. Endpoint-এর security group container থেকে port 443 অনুমোদন করে না

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Timeout মানে network-এর সমস্যা, আর endpoint-এর security group-কে caller থেকে HTTPS অনুমোদন করতে হয়। Key-র permission না থাকলে access error আসে, timeout নয়। Interface endpoint DNS ও private address ব্যবহার করে, route table-এর entry হলো gateway endpoint-এর জন্য। Secret-এর Region সমস্যা নয়।

</details>

## Question 4

**Domain:** Security
**Topic:** Network ACLs

Public subnet-এর একটি application একটি জানা IP address range থেকে অবাঞ্ছিত traffic পাচ্ছে। Security group-কে বাকি সব জায়গা থেকে HTTPS অনুমোদন করে যেতে হবে।

Developer-এর কী করা উচিত?

- A. Security group-এ একটি deny rule যোগ করা
- B. Subnet-এর network ACL-এ একটি deny rule যোগ করা, যার নম্বর allow rule-এর চেয়ে ছোট
- C. Subnet থেকে internet gateway-র route সরানো
- D. ওই range deny করে এমন একটি endpoint policy যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Network ACL deny rule সমর্থন করে, আর সবচেয়ে ছোট নম্বর আগে যাচাই হয়। Security group শুধু allow করে। Route সরালে কেউই application-এ পৌঁছাতে পারত না। Endpoint policy শুধু VPC endpoint দিয়ে যাওয়া traffic-এ কাজ করে।

</details>

## Question 5

**Domain:** Security
**Topic:** Choosing a private path

NAT gateway ছাড়া private subnet-এর একটি function-কে Amazon DynamoDB-তে লিখতে হবে এবং Amazon Bedrock Converse API দিয়ে একটি model call করতে হবে। Traffic public internet-এ যেতে পারবে না।

Function-এর কোন দুটি endpoint লাগবে? (Select TWO.)

- A. DynamoDB-র জন্য একটি gateway endpoint
- B. Amazon Bedrock-এর জন্য একটি gateway endpoint
- C. `bedrock`-এর জন্য একটি interface endpoint
- D. `bedrock-runtime`-এর জন্য একটি interface endpoint
- E. `execute-api`-র জন্য একটি interface endpoint

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** DynamoDB-র gateway endpoint আছে, আর model call যায় runtime endpoint-এ। Gateway endpoint আছে শুধু S3 ও DynamoDB-র। "runtime" ছাড়া endpoint-টি model ও setting পরিচালনার জন্য। শেষেরটি API Gateway-র private API-র জন্য।

</details>
