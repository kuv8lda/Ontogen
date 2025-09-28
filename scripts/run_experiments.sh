# helper script (not executed by the agent automatically on Windows)
# Use the following PowerShell commands to run experiments manually:
# A: $env:ONT_MEMORY_STORE = '0'; .\ontogen_env\Scripts\python.exe .\scripts\dynamic_test.py > logs\exp_A_stdout.txt
# B: Remove env or set to '1': Remove-Item Env:\ONT_MEMORY_STORE; .\ontogen_env\Scripts\python.exe .\scripts\dynamic_test.py > logs\exp_B_stdout.txt
# C: same as B (current branch includes nonce + gen param changes): .\ontogen_env\Scripts\python.exe .\scripts\dynamic_test.py > logs\exp_C_stdout.txt
