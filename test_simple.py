import subprocess

def test_simple_runs_and_outputs_welcome():
    p = subprocess.run(["./simple.py"], capture_output=True, text=True)
    assert p.returncode == 0
    assert p.stdout == "Welcome\n"

if __name__ == '__main__':
    test_simple_runs_and_outputs_welcome()
    print('test passed')
