Creating a GUI with QT designer and using PyQT to work out its controls.
I'm not the least bit knowledegable on getting different versions running, so this is only applicable to Windows 11 to the best of my knowledge.
I used PyInstaller <a href="[https://www.example.com](https://pyinstaller.org/en/stable/)">PyInstaller</a> to get this running, and if you have that installed along with the pulled code from this repository, then run 'PyInstaller main.py -n GiveItAName' and it should work.
Using the connect feature:
  By default the application will connect to isoptera.lcsc.edu:5005, my server, if you don't enter any arguments in the IP text input, or you can give it a different port number, some possible examples that may have an active server being 5020, 5025, 5050, 5069, 5097, and 5169. 
  If you have another server at a different website then enter your server information and port as 'YourServerURL.com:PORT'
