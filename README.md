How to run:

1. Install Ollama
	here is the windows download link: https://ollama.com/download/windows

2. Run the program either through the executable or the bat file
Option 1:
	navigate to the directory that you installed this in and go into dist then run the summarizer.exe with the following command:

		summarizer.exe --token [put your personal token here] --project [put the project id here --days [number of days into commit history to summarize] --style [put the style of generation here (concise, changelog, long)] --out ..\summaries\[name of txt file to save to]

Optional param --url:
	If you aren't hosting your gitlab on https://gitlab.msu.edu then you need to pass whatever address you are using into this arg
Optional param --model:
	if you want a more powerful model with better reasoning and you have the hardware for it, just put
	--model deepseek and it will generate your summary with a more powerful model

Optional param --style:
	will determine the output of the llm with: consise, changelog, and long being the 3 options


Questions:
	How to find/create a personal key on gitlab?:
		1. Click on your profile icon on the gitlab homepage
		2. Select "Preferences"
		3. Find "Access Tokens" on the left side bar and click it
		4. Either choose an existing token or click "Add New Token"
		5. Make sure to give the token the "read-api" perm but you can add others if you want
		6. MAKE SURE TO COPY THE TOKEN ID IT WILL ONLY BE SHOWN ONCE

	How to find project ID on gitlab?
		1. Navigate to the homepage of the repo you want the ID of
		2. Click on the button with the verticle 3 dots in the top left, this should show you the project ID

	How to change where the summary outputs to?
		Simply change the --out command path to whereever you want the file outputted to it defaults to a summary folder
		in the project

	