You get a NAME such as 2_0_plain_haiku. The prompt file is /home/user/probe/prompts/<NAME without the last part>.md, e.g. prompts/2_0_plain.md.
Read it in full (use allow_large if needed). It is a set of Magic: The Gathering positions; choose one option for each. Read no other file, run no other commands, message nobody and search nothing: your own judgement only.
Then use the Write tool once to create /home/user/probe/ans/<NAME>.json, a JSON object mapping every position id to {"pick": "<letter>", "why": "<max 15 words>"}. Reply only "done".
