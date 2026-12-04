# Classifier eval: held-out test split

- Dataset: `zefang-liu/phishing-email-dataset` @ `34085a032c12` (lgpl-3.0)
- Test rows: 1752 (654 phishing / 1098 legitimate)
- Model: `models/distilbert-phish` (DistilBERT, max_len 256)
- Device: NVIDIA GeForce RTX 4060, torch 2.6.0+cu124, transformers 5.26.0
- Code commit: `4fbb432`, run at 2026-12-04 13:37:14 -0800

Phishing is the positive class. FPR = legitimate emails flagged as phishing.

| Model | Precision | Recall | F1 | FPR | Accuracy | FP | FN |
|---|---|---|---|---|---|---|---|
| DistilBERT (fine-tuned) | 0.9817 | 0.9832 | 0.9824 | 0.0109 | 0.9869 | 12 | 11 |
| Heuristic baseline (URL rules + phrases) | 0.8182 | 0.0963 | 0.1724 | 0.0128 | 0.6547 | 14 | 591 |

## Confusion matrix (DistilBERT)

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| Actually legitimate | 1086 | 12 |
| Actually phishing | 11 | 643 |

## Latency (one email per call, tokenization included)

200 test emails on NVIDIA GeForce RTX 4060: mean 4.6 ms, p50 4.6 ms, p95 7.0 ms, max 11.8 ms.

## Failure cases

Excerpts are sanitized: URLs, addresses, phone numbers and long numbers are redacted, and the text is truncated.

### False positives (legitimate, flagged)

| p(phishing) | Excerpt |
|---|---|
| 0.997 | re : ios requests company user id password duke duke kyg 4399 g eprime eprime rpm 3752 p sempra sempra sew 2983 u coral coral bcy 8736 h texaco texaco xvn 4672 m western western zum 5763 n dynegy dynegy oyc 3527 a oneok oneok wrv 4782 x que ... |
| 0.992 | just for fun - atto 0136 . gif |
| 0.992 | registration confirmation from spinner . com thank you for joining spinner . com : the web ' s largest source of free streaming music just wanted to confirm your registration with spinner - - you now have complete access to spinner ' s 150 ... |
| 0.990 | May 7, 2002 Dear [EMAIL]: Congratulations! On behalf of Frito-Lay, Inc., we are pleased to advise you that you've won Fourth Prize in the 3D's(R) Malcolm in the Middle(TM) Sweepstakes. Fourth Prize consists of 1 manufacturer's coupon redeem ... |
| 0.971 | free trial : europe and asia energy information ! dear colleague : energy argus has just launched two new bi - monthly publications that focus on the european and asian energy markets - argus power europe and argus asia gas & power . and - ... |

### False negatives (phishing, missed)

| p(phishing) | Excerpt |
|---|---|
| 0.002 | re : re : re : your document please read the attached file . |
| 0.002 | adelaide temple max _ effects _ and _ at _ min _ costs . _ bye for now shanel |
| 0.004 | Aware 8sLLCovering All 50 StatesÂ Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â Â July 29, 2002Â Â Â Â Â Â Â Covering All 50 ... |
| 0.004 | get out of debt fast ! - ukjx > dear fellow entrepreneur , > > i never thought i 'd be the one telling you this . . . > > i actually read a piece of e - mail & i ' m going to europe on the = proceeds ! > > hello ! > > my name is karen lidde ... |
| 0.005 | BAD MSG:PAM: -------------------- Start SpamAssassin results ---------------------- SPAM: This mail is probably spam. The original message has been altered SPAM: so you can recognise or block similar unwanted mail in future. SPAM: See [URL] ... |
