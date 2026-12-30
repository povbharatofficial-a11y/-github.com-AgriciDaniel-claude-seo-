"""Puts the sculpted statue inside the page: scene.src.html + statue.* -> index.html"""
import base64, os
d = os.path.dirname(os.path.abspath(__file__)); r = lambda n, m='r': open(os.path.join(d, n), m).read()
open(os.path.join(d, 'index.html'), 'w').write(r('scene.src.html').replace('/*STATUE_JSON*/null', r('statue.json')).replace('/*STATUE_B64*/', base64.b64encode(r('statue.bin', 'rb')).decode()))
