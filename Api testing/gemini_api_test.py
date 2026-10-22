from google import genai
import subprocess


prompt="print the first 10 fibonacci numbers without using loop, but only using recursion and store them in a list. Then print the list."
client = genai.Client()
response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents="You are a helpful research assistant affluent in Python and several libraries. You are also a master in physics, chemistry and maths, able to code formulas and optimise equations in efficient python code. " + prompt + " Write only one Python script. No output text, only the code. Make no comments. Do not include any explanations or additional text. The code should be complete and ready to run. Make no mistakes"
)

if response.text.startswith("```") and response.text.endswith("```"):
    index = response.text.find("\n")
    if index != -1:
        code = response.text[index+1:-3].strip()

temp_filename = 'temp_run.py'
with open(temp_filename,'w') as temp_file:
    temp_file.write(code)

try:
    result = subprocess.run(
        ['python', temp_filename],
        capture_output=True,
        text=True, #so that it does not give in bytes
        timeout = 10,
    )

    if result.returncode == 0:
        print("Script executed successfully.")
        print("Output:")
        print(result.stdout)
    else:
        print("Script execution failed with return code:", result.returncode)
        print("Error:")
        print(result.stderr)


except subprocess.TimeoutExpired:
    print("The script took too long to run and was terminated.")
    result = None


