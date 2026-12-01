import json
import os
import sys
import urllib.request

URL = os.environ['MAKEFUN_ENV_URL']
SQUARES = [chr(97 + 2 * (i % 4) + (i // 4) % 2) + str(i // 4 + 1)
           for i in range(32)]
XY = {s: (ord(s[0]) - 97, int(s[1]) - 1) for s in SQUARES}
AT = {v: k for k, v in XY.items()}


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(),
                                 {'content-type': 'application/json'})
    with urllib.request.urlopen(req) as response:
        return json.load(response)


def paths(move):
    return [move[i:i + 2] for i in range(0, len(move), 2)]


def after(board, move):
    result = board.copy()
    path = paths(move)
    piece = result.pop(path[0])
    for start, end in zip(path, path[1:]):
        x, y = XY[start]
        xx, yy = XY[end]
        if abs(xx - x) == 2:
            result.pop(AT[((x + xx) // 2, (y + yy) // 2)], None)
    x, y = XY[path[-1]]
    if piece == 'b' and y == 7 or piece == 'w' and y == 0:
        piece = piece.upper()
    result[path[-1]] = piece
    return result


def danger(board, mine):
    attacked = set()
    for square, piece in board.items():
        if piece not in 'bwBW' or piece.lower() == mine:
            continue
        x, y = XY[square]
        directions = (1, -1) if piece.isupper() else (1,) if piece == 'b' else (-1,)
        for dy in directions:
            for dx in (-1, 1):
                target = AT.get((x + dx, y + dy))
                landing = AT.get((x + 2 * dx, y + 2 * dy))
                if target and landing and target in board and board[target].lower() == mine and landing not in board:
                    attacked.add(target)
    return attacked


def choose(position, legal):
    board = dict(zip(SQUARES, position.split()[0]))
    first = paths(legal[0])[0]
    mine = board[first].lower()
    direction = 1 if mine == 'b' else -1

    def score(move):
        path = paths(move)
        result = after(board, move)
        target = path[-1]
        x, y = XY[target]
        taken = len(board) - len(result)
        original = board[path[0]]
        piece = result[target]
        advance = direction * (y - XY[path[0]][1])
        threatened = danger(result, mine)
        exposed = sum(135 if result[s].isupper() else 100 for s in threatened)
        safety = 0
        if target not in threatened:
            safety += 18
        if y in (0, 7) or x in (0, 7):
            safety += 8
        if original.islower() and piece.isupper():
            safety += 90
        return (taken * 145 + safety + advance * 7 + (3.5 - abs(x - 3.5)) * 3
                - exposed * 0.75)

    return max(legal, key=lambda move: (score(move), move))


while True:
    game = post('/game', {})
    if game['status'] == 'done':
        break
    while game['status'] == 'your_move':
        game = post('/move', {'game': game['game'],
                              'move': choose(game['position'], game['legal_moves'])})
    print(game.get('outcome'), file=sys.stderr)
