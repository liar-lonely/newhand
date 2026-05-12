# Sokoban - 修复墙检查bug

level = [
    [1, 1, 1, 1, 1, 1, 1, 1, 1],
    [1, 1, 1, 0, 4, 0, 1, 1, 1],
    [1, 0, 3, 3, 3, 3, 3, 0, 1],
    [1, 0, 2, 2, 2, 2, 2, 0, 1],
    [1, 0, 0, 0, 1, 0, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1, 1, 1],
]

# 创建"墙地图" - 只区分墙和非墙
wall_map = [[1 if c == 1 else 0 for c in row] for row in level]
print("墙地图:")
for y, row in enumerate(wall_map):
    print(f"Row{y}: {row}")

from collections import deque

def find_player(lvl):
    for y in range(len(lvl)):
        for x in range(len(lvl[0])):
            if lvl[y][x] == 4:
                return (x, y)

def get_boxes(lvl):
    return [(x, y) for y in range(len(lvl)) for x in range(len(lvl[0])) if lvl[y][x] == 3]

def get_targets(lvl):
    return [(x, y) for y in range(len(lvl)) for x in range(len(lvl[0])) if lvl[y][x] == 2]

player = find_player(level)
boxes = tuple(get_boxes(level))
targets = get_targets(level)

print(f"\n初始: 玩家{player}, 箱子{boxes}")
print(f"目标: {targets}")
print("开始BFS...")

queue = deque([(player, boxes, [])])
visited = {(player, boxes): 0}

step = 0
directions = [('left', -1, 0), ('right', 1, 0), ('up', 0, -1), ('down', 0, 1)]

while queue:
    (px, py), boxes_tuple, path = queue.popleft()
    step += 1
    
    if step % 5000 == 0:
        print(f"步骤: {step}, 队列: {len(queue)}, 已访问: {len(visited)}")
    
    if set(boxes_tuple) == set(targets):
        print(f"\n*** 找到解法！共 {len(path)} 步 ***")
        print(" -> ".join(path))
        break
    
    for name, dx, dy in directions:
        new_px, new_py = px + dx, py + dy
        
        # 使用wall_map检查是否是墙！
        if new_py < 0 or new_py >= len(wall_map) or new_px < 0 or new_px >= len(wall_map[0]):
            continue
        if wall_map[new_py][new_px] == 1:  # ← 修复：使用wall_map
            continue
        
        new_boxes = list(boxes_tuple)
        
        if (new_px, new_py) in new_boxes:
            box_new_x = new_px + dx
            box_new_y = new_py + dy
            
            # 箱子后面也用wall_map检查
            if wall_map[box_new_y][box_new_x] == 1:
                continue
            if (box_new_x, box_new_y) in new_boxes:
                continue
            
            new_boxes.remove((new_px, new_py))
            new_boxes.append((box_new_x, box_new_y))
        
        state = (new_px, new_py, tuple(sorted(new_boxes)))
        
        if state not in visited:
            visited[state] = len(path) + 1
            queue.append(((new_px, new_py), tuple(new_boxes), path + [name]))

else:
    print(f"\n搜索完成！共 {step} 步，未找到解法")