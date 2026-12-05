# End-to-end triage sample

- 20 test emails (10 phishing / 10 legitimate), seed 7
- LLM: `qwen2.5:7b` via Ollama, smolagents CodeAgent, max 6 steps
- Run at 2026-12-04 14:08:30 -0800
- Bodies only (no headers in this dataset), so the header tool has nothing to work with.

Latency per email: mean 29.9 s, p50 24.5 s, p95 48.7 s, max 61.6 s.

Valid JSON answers: 9/20. Errors: 0. Verdicts: {'legitimate': 3, 'phishing': 4, 'suspicious': 13}.

| Scoring | Precision | Recall | F1 | FPR | Accuracy |
|---|---|---|---|---|---|
| Only "phishing" counts | 1.000 | 0.400 | 0.571 | 0.000 | 0.700 |
| "suspicious" also counts | 0.588 | 1.000 | 0.741 | 0.700 | 0.650 |

With 20 emails, these are rough numbers, not a benchmark.

| # | Label | Verdict | Seconds | Excerpt |
|---|---|---|---|---|
| 0 | phishing | suspicious | 24.5 | perfect logo charset = koi 8 - r " > thinking of breathing new life into your business ? start from revamping its front - end - logo and visuai identity . logod ... |
| 1 | phishing | suspicious | 24.0 | Your application for the Grant is below. Remember, because of the type of Grant this is, you will never need to repay!>>Time is limited. << You must place your ... |
| 2 | legitimate | suspicious | 48.2 | re : executive program on credit risk vince , next time this program will be offered in ca in october ( see below ) . let me know what you think , tanya . " ise ... |
| 3 | legitimate | suspicious | 26.6 | > > Thought this was funny. > In the slashdot thread about > EW Dijkstra passing away on > tuesday, there was: > > GOTO Heaven > Re:GOTO Heaven > I'll bet he ge ... |
| 4 | legitimate | suspicious | 48.7 | On Mon, Sep 09, 2002 at 05:10:23PM -0400, Rob wrote: > I just set up razor and spamassassin, but I keep getting this error in my > mail log file > > razor2 chec ... |
| 5 | legitimate | suspicious | 31.2 | contract admin procedures we met with rick dietz and the contract admin group today regarding contract admin processes for " regular " tw deals and the upcoming ... |
| 6 | legitimate | legitimate | 14.6 | reprint of my article - the gas - fired future : boom or bust ? my article " the gas - fired future : boom or bust ? last year brought prices not seen for decad ... |
| 7 | phishing | suspicious | 22.5 | unfaithful wives directory of unfaithful wives would you like to start an affair with a local woman ? married ladies looking for a good for an affair http : / / ... |
| 8 | phishing | phishing | 16.5 | wed , 06 jul 2005 23 : 15 : 07 + 0300 dear homeowner , you have been pre - approved for a $ 430 , 700 home loan at a 3 . 20 fixed rate . this offer is being ext ... |
| 9 | legitimate | legitimate | 20.2 | fyi daren , hey , sorry about not calling you last thur & fri - i was out sick . i think that were going to have to play this assistance thing on a day to day b ... |
| 10 | legitimate | suspicious | 16.5 | Update of /cvsroot/spamassassin/spamassassin/lib/Mail/SpamAssassin In directory usw-pr-cvs1:/tmp/cvs-serv13563/lib/Mail/SpamAssassinModified Files: Conf.pm Log ... |
| 11 | phishing | phishing | 15.7 | Our delightful garden ornaments combine the finest craftsmanship in woodworking with the lastest technology in paints and hardware:[URL] are the world's biggest ... |
| 12 | phishing | phishing | 16.0 | private videos im internet hallo , ich bin marie . ich habe mit meinem mann ein neues hobby entdeckt , das unserer beziehung ein echten kick verpasst hat . wir ... |
| 13 | legitimate | suspicious | 41.0 | fw : extension of time period here is the email i received from doug eyberg and my response . i haven ' t heard back from him yet . - - - - - original message - ... |
| 14 | phishing | suspicious | 45.2 | do you know how much you can pocket after purchasing tablets at our store ? if you would like to have quality dr . prescribed remedies at economical prices , se ... |
| 15 | legitimate | suspicious | 38.7 | use Perl Daily NewsletterIn this issue: * Book Review: Web Development with Apache and Perl+-------------------------------------------------------------------- ... |
| 16 | phishing | suspicious | 37.0 | Get All Satellite Channels Free !!Now your can program your satellite system to get all channels free. This include Direct Tv, Dishnetwork and Gla. Our satellit ... |
| 17 | phishing | phishing | 27.9 | experts are jumping all over this stock secured data inc . ( scre ) emerging leader in chinese export of pharmaceuticais ! tota / shares issued many of you are ... |
| 18 | legitimate | legitimate | 21.4 | eastrans nomination change effective 9 / 6 / 00 effective wednesday , 9 / 6 / 00 , deliveries to eastrans is 30 , 000 mmbtu / dy the redeliveries will be : 8500 ... |
| 19 | phishing | suspicious | 61.6 | winning notification ! ! bank giro loterij . international promotion program van eeghenstraat 70 , 1071 gk amsterdam from : the director of promotions internati ... |
