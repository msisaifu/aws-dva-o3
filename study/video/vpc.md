# VPC and private connectivity for developers

**Sources:** manus/day-12.md, gemini/day-17.md

## Which path does the packet take?

- Why did my function suddenly **time out**?
- How do I reach AWS **without the internet**?

### Narration

You connect a Lambda function to a database, and it works. Then you notice that the payment service has stopped answering.
+ Why does a function time out just because it joined a network?
+ And how can it reach DynamoDB, or a secret, without going through the internet?
You don't need to be a network engineer for this. You need one question. Which path does the packet take?

## Public or private?

| | Public subnet | Private subnet |
| --- | --- | --- |
| Way out | **Internet gateway** | None, or a **NAT gateway** |
| Reached from outside | Yes, with a public address | No |
| Put here | Load balancers, NAT gateways | Functions, databases |

### Narration

A VPC is your own private network. You divide it into subnets, and each one belongs to a single Availability Zone.
+ What makes a subnet public is its route table. If there's a route to an internet gateway, it's public. The name doesn't matter.
+ From outside, you can reach something in a public subnet, if it has a public address and its security group agrees. Not in a private one.
+ So load balancers and NAT gateways go in public subnets. Your functions and databases stay private.
A NAT gateway lets private resources open connections to the outside. Nobody outside can use it to come in.

## Two kinds of firewall

| | Security group | Network ACL |
| --- | --- | --- |
| Protects | One **interface** | A whole **subnet** |
| Replies | Allowed automatically | You allow them yourself |
| Can deny? | No | **Yes** |

### Narration

There are two kinds of firewall, and they work differently.
+ A security group protects one thing, such as an instance, a function or a database. A network ACL protects the whole subnet.
+ A security group is stateful. If a request is allowed in, the reply is allowed out. A network ACL has no memory, so you need a rule in each direction.
+ And only a network ACL can deny. If the question says, block this one address range, that's your answer.
For a database, let its security group accept traffic from the function's security group. Then it doesn't matter when addresses change.

## Question 1

**Domain:** Security
**Topic:** Network ACLs

A public application receives unwanted traffic from one known range of IP addresses. Everyone else must still have access.

What should the developer do?

- A. Add a deny rule to the security group
- B. Remove the route to the internet gateway
- C. Add a deny rule to the network ACL with a low rule number
- D. Move the application to a private subnet

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Network ACLs support deny rules, and the lowest number is evaluated first. Security groups can only allow. Removing the route or moving the application would block everybody.

</details>

## Lambda joins your VPC

- It can now reach **private** resources
- It follows **your** routes, and loses the internet
- A **public subnet doesn't help**
- The role needs **`AWSLambdaVPCAccessExecutionRole`**

### Narration

By default, a Lambda function runs in a network that AWS manages. It can reach the internet, but not your private database. So you attach it to your VPC.
+ Now it can reach the database.
+ But all of its traffic follows your routes. If your subnets have no way out, neither does the function. That's why the payment service went quiet.
+ Many people then try a public subnet. It doesn't help, because the function never gets a public address. It needs a NAT gateway.
+ The role also needs permission to create network interfaces. There's a managed policy for that.
And if a function doesn't need anything private, leave it out of the VPC. Attaching it isn't a security upgrade.

## Private doors to AWS

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| Services | Only **S3 and DynamoDB** | **Most** services |
| Works through | The **route table** | A private **address** |
| Cost | No extra charge | Per hour and gigabyte |

### Narration

What if the function only needs AWS services? Then you don't need the internet at all. A VPC endpoint is a private door to one service.
+ A gateway endpoint exists for exactly two services. S3 and DynamoDB. An interface endpoint covers most of the others.
+ The gateway type is an entry in the route table. The interface type puts a private address in your subnet, using a technology called PrivateLink.
+ Gateway endpoints come at no extra charge. You pay for interface endpoints by the hour, and by the gigabyte.
So for S3 and DynamoDB at the lowest cost, choose the gateway.

## Question 2

**Domain:** Security
**Topic:** VPC endpoints

A function in private subnets sends terabytes to an S3 bucket in the same Region through a NAT gateway. The traffic must now avoid the public internet, at the LOWEST cost.

What should the developer add?

- A. A gateway endpoint for S3
- B. An interface endpoint for S3
- C. A second NAT gateway
- D. An internet gateway route in the private subnets

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A gateway endpoint has no additional charge, and this data no longer passes through the NAT gateway. An interface endpoint is private too, but it costs money for each hour and gigabyte. The other options still use a path to the internet.

</details>

## Choosing the path

```flow
**DynamoDB or S3:** gateway endpoint
**Secrets Manager:** interface endpoint
**Amazon Bedrock:** interface endpoint for `bedrock-runtime`
**An API on the internet:** NAT gateway
```

### Narration

Let's trace four calls from the same private function.
+ To DynamoDB or S3, add a gateway endpoint to the route table of the function's subnets.
+ To Secrets Manager, create an interface endpoint. Its security group must allow port four hundred and forty-three from the function.
+ To call a model in Amazon Bedrock, you need the runtime endpoint. The other Bedrock endpoint is for managing models.
+ And to an ordinary API on the internet, only a NAT gateway will do. No endpoint leads there.
With private DNS turned on, the usual service name leads to the endpoint. So your code doesn't change at all.

## A path isn't a permission

- **Timeout:** the **network** is blocking you
- **`AccessDenied`:** a **permission** is missing
- **`aws:SourceVpce`:** accept requests only through **your** endpoint

### Narration

Now, the most useful trick in this lesson. Look at how it fails.
+ If the request hangs until it times out, look at the network. Check the route, the security group, or a missing endpoint.
+ If you get access denied straight away, the network is fine. Something in IAM is missing.
+ An endpoint is only a path. IAM still decides every request. But you can combine them. With a condition on the endpoint, a bucket accepts requests only if they come through your private door.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Interface endpoints

A function in a private subnet reads a secret through a new interface endpoint with private DNS. The IAM policy is correct. Every request times out.

What is the MOST likely cause?

- A. The secret must be rotated first
- B. The endpoint is missing from the route table
- C. The role is missing `kms:Decrypt`
- D. The endpoint's security group doesn't allow port 443 from the function

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A timeout points to the network, and the endpoint's security group must accept HTTPS from the function. A missing permission gives an access error instead. Route table entries belong to gateway endpoints, and rotation has nothing to do with the connection.

</details>

## Recap

- **Private resource:** attach the function to **private** subnets
- **S3, DynamoDB:** gateway endpoint
- **Other AWS services:** interface endpoint
- **Internet:** NAT gateway

### Narration

Here's the whole lesson in four lines.
+ Attach a function to a VPC only when it needs something private.
+ For S3 and DynamoDB, use a gateway endpoint.
+ For other AWS services, use an interface endpoint, and check its security group.
+ For the internet, use a NAT gateway.
In the lab, you lock a function in a private network and watch it hang. Then you open one door at a time, without touching the code.
