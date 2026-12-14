import ipywidgets as widgets
from IPython.display import display, HTML
import random

# Multi-Agent Architecture Visualization Widget
class MultiAgentVisualizer:
    def __init__(self):
        self.agent_counts = {'tools': 5, 'swarm': 4, 'graph': 5, 'flow': 3}
        self.animation_running = False
        self.setup_widgets()
        
    def setup_widgets(self):
        # Architecture selector
        self.arch_selector = widgets.ToggleButtons(
            options=['Agents as Tools 🛠️', 'Swarm 🐝', 'Graph 🗺️', 'Structured Flow ➡️'],
            value='Agents as Tools 🛠️',
            description='Architecture:',
            style={'description_width': 'initial'}
        )
        
        # Add/Remove agent buttons
        self.add_tools_btn = widgets.Button(description='+ Agent', button_style='success')
        self.remove_tools_btn = widgets.Button(description='- Agent', button_style='danger')
        self.add_swarm_btn = widgets.Button(description='+ Agent', button_style='success')
        self.remove_swarm_btn = widgets.Button(description='- Agent', button_style='danger')
        self.add_graph_btn = widgets.Button(description='+ Agent', button_style='success')
        self.remove_graph_btn = widgets.Button(description='- Agent', button_style='danger')
        self.add_flow_btn = widgets.Button(description='+ Agent', button_style='success')
        self.remove_flow_btn = widgets.Button(description='- Agent', button_style='danger')
        
        # Animation button
        self.play_animation_btn = widgets.Button(description='Play Animation', button_style='info')
        
        # Output area
        self.output = widgets.Output()
        
        # Event handlers
        self.arch_selector.observe(self.on_arch_change, names='value')
        self.add_tools_btn.on_click(lambda b: self.add_agent(self.get_current_arch()))
        self.remove_tools_btn.on_click(lambda b: self.remove_agent(self.get_current_arch()))
        self.add_swarm_btn.on_click(lambda b: self.add_agent(self.get_current_arch()))
        self.remove_swarm_btn.on_click(lambda b: self.remove_agent(self.get_current_arch()))
        self.add_graph_btn.on_click(lambda b: self.add_agent(self.get_current_arch()))
        self.remove_graph_btn.on_click(lambda b: self.remove_agent(self.get_current_arch()))
        self.add_flow_btn.on_click(lambda b: self.add_agent(self.get_current_arch()))
        self.remove_flow_btn.on_click(lambda b: self.remove_agent(self.get_current_arch()))
        
        self.play_animation_btn.on_click(self.play_animation)
        
        self.render()
    
    def get_current_arch(self):
        arch_map = {
            'Agents as Tools 🛠️': 'tools',
            'Swarm 🐝': 'swarm', 
            'Graph 🗺️': 'graph', 
            'Structured Flow ➡️': 'flow'
        }
        return arch_map[self.arch_selector.value]
    
    def add_agent(self, arch_type):
        self.animation_running = False
        if self.agent_counts[arch_type] < 8:
            self.agent_counts[arch_type] += 1
            self.render()
    
    def play_animation(self, b):
        arch = self.get_current_arch()
        count = self.agent_counts[arch]
        if count > 0:
            self.animation_running = True
            self.set_buttons_disabled(True)
            
            if arch == 'tools':
                # For tools pattern, create alternating sequence: agent -> orchestrator -> agent -> orchestrator
                agent_order = [random.choice(range(count)) for _ in range(count * 2)]
                animation_sequence = []
                for agent in agent_order:
                    animation_sequence.append(('agent', agent))
                    animation_sequence.append(('orchestrator', None))
            elif arch == 'flow':
                order = list(range(count)) * 2
            elif arch == 'graph':
                base_order = self.get_graph_traversal_order(count)
                # Create continuous path by connecting end to start
                order = []
                for cycle in range(2):
                    if cycle == 0:
                        order.extend(base_order)
                    else:
                        # Find path from last node to first node of next cycle
                        last_node = order[-1]
                        first_node = base_order[0]
                        if self.are_nodes_connected(last_node, first_node, count):
                            order.extend(base_order)
                        else:
                            # Find a connecting path
                            path = self.find_path(last_node, first_node, count)
                            if path and len(path) > 1:
                                order.extend(path[1:])  # Skip first node as it's already the last
                            order.extend(base_order[1:])  # Skip first node to avoid duplicate
            else:
                order = [random.choice(range(count)) for _ in range(count * 2)]
            
            # Handle tools pattern with special animation sequence
            if arch == 'tools':
                for idx, (element_type, element_id) in enumerate(animation_sequence):
                    if not self.animation_running:
                        break
                    with self.output:
                        self.output.clear_output(wait=True)
                        if element_type == 'agent':
                            display(HTML(self.generate_tools_html(highlight_agent=element_id)))
                        else:  # orchestrator
                            display(HTML(self.generate_tools_html(highlight_orchestrator=True)))
                    import time
                    time.sleep(0.3)
            else:
                # Handle other patterns with original logic
                for idx, i in enumerate(order):
                    if not self.animation_running:
                        break
                    with self.output:
                        self.output.clear_output(wait=True)
                        if arch == 'swarm':
                            display(HTML(self.generate_swarm_html(highlight_agent=i)))
                        elif arch == 'flow':
                            display(HTML(self.generate_flow_html(highlight_agent=i)))
                        elif arch == 'graph':
                            prev_agent = order[idx-1] if idx > 0 else None
                            # Only show edge if nodes are actually connected
                            edge_to_show = None
                            if prev_agent is not None and self.are_nodes_connected(prev_agent, i, count):
                                edge_to_show = (prev_agent, i)
                            display(HTML(self.generate_graph_html(highlight_agent=i, highlight_edge=edge_to_show)))
                    import time
                    time.sleep(0.3)
            
            self.animation_running = False
            self.set_buttons_disabled(False)
            # Reset to normal
            with self.output:
                self.output.clear_output(wait=True)
                if arch == 'tools':
                    display(HTML(self.generate_tools_html()))
                elif arch == 'swarm':
                    display(HTML(self.generate_swarm_html()))
                elif arch == 'flow':
                    display(HTML(self.generate_flow_html()))
                elif arch == 'graph':
                    display(HTML(self.generate_graph_html()))
    
    def remove_agent(self, arch_type):
        self.animation_running = False
        if self.agent_counts[arch_type] > 1:
            self.agent_counts[arch_type] -= 1
            if arch_type == 'swarm' and hasattr(self, 'swarm_positions'):
                self.swarm_positions.pop()
            self.render()
    
    def are_nodes_connected(self, node1, node2, count):
        pairs = self.get_graph_pairs(count)
        for s, e in pairs:
            if (s == node1 and e == node2) or (s == node2 and e == node1):
                return True
        return False
    
    def get_graph_pairs(self, count):
        pairs = []
        if count == 1:
            pairs = []
        elif count == 2:
            pairs = [(0,1)]
        else:
            # Create a cycle connecting all nodes
            for i in range(count):
                pairs.append((i, (i + 1) % count))
            
            # Add some cross connections for complexity
            if count >= 4:
                pairs.append((0, count//2))
            if count >= 5:
                pairs.append((1, count-1))
            if count >= 6:
                pairs.append((2, count-2))
            if count >= 7:
                pairs.append((3, count-3))
            if count >= 8:
                pairs.append((0, count-2))
        return pairs
    
    def get_graph_traversal_order(self, count):
        # Build adjacency list from connection pairs
        pairs = self.get_graph_pairs(count)
        
        # Create adjacency list
        adj = {i: [] for i in range(count)}
        for s, e in pairs:
            if s < count and e < count:
                adj[s].append(e)
                adj[e].append(s)
        
        # Find connected components and traverse only the largest one
        visited = set()
        components = []
        
        for i in range(count):
            if i not in visited:
                component = []
                queue = [i]
                while queue:
                    node = queue.pop(0)
                    if node not in visited:
                        visited.add(node)
                        component.append(node)
                        queue.extend([n for n in adj[node] if n not in visited])
                components.append(component)
        
        # Use largest connected component
        largest_component = max(components, key=len) if components else [0]
        start = random.choice(largest_component)
        
        # DFS traversal within connected component only
        visited = set()
        order = []
        
        def dfs(node):
            if node not in visited and node in largest_component:
                visited.add(node)
                order.append(node)
                neighbors = [n for n in adj[node] if n not in visited and n in largest_component]
                random.shuffle(neighbors)
                for neighbor in neighbors:
                    dfs(neighbor)
        
        dfs(start)
        return order
    
    def find_path(self, start, end, count):
        # BFS to find shortest path between two nodes
        pairs = self.get_graph_pairs(count)
        adj = {i: [] for i in range(count)}
        for s, e in pairs:
            if s < count and e < count:
                adj[s].append(e)
                adj[e].append(s)
        
        if start == end:
            return [start]
        
        visited = set()
        queue = [(start, [start])]
        
        while queue:
            node, path = queue.pop(0)
            if node in visited:
                continue
            visited.add(node)
            
            for neighbor in adj[node]:
                if neighbor == end:
                    return path + [neighbor]
                if neighbor not in visited:
                    queue.append((neighbor, path + [neighbor]))
        
        return None
    
    def set_buttons_disabled(self, disabled):
        self.arch_selector.disabled = disabled
        self.add_tools_btn.disabled = disabled
        self.remove_tools_btn.disabled = disabled
        self.add_swarm_btn.disabled = disabled
        self.remove_swarm_btn.disabled = disabled
        self.add_graph_btn.disabled = disabled
        self.remove_graph_btn.disabled = disabled
        self.add_flow_btn.disabled = disabled
        self.remove_flow_btn.disabled = disabled
        self.play_animation_btn.disabled = disabled
    
    def on_arch_change(self, change):
        self.animation_running = False
        self.render()
    

    
    def generate_tools_html(self, highlight_agent=None, highlight_orchestrator=False):
        count = self.agent_counts['tools']
        
        # Orchestrator at bottom center
        orch_x, orch_y = (500 - 80) / 2, 200
        orch_color = '#e89835' if highlight_orchestrator else '#e74c3c'
        orch_scale = 'transform:scale(1.2);' if highlight_orchestrator else ''
        orchestrator_html = f'<div style="position:absolute;left:{orch_x}px;top:{orch_y}px;width:80px;height:80px;background:{orch_color};border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;font-size:12px;{orch_scale}">Orchestrator</div>'
        
        # Tool agents in a horizontal line above orchestrator
        agents_html = ''
        connections = ''
        
        # Calculate spacing for agents in a line - centered
        container_width = 500
        total_agent_width = count * 60 + (count - 1) * 20  # 60px agents + 20px spacing
        start_x = (container_width - total_agent_width) / 2
        
        for i in range(count):
            # Position agents in horizontal line - centered
            x = start_x + i * 80  # 60px agent + 20px spacing
            y = 80
            
            color = '#e89835' if highlight_agent == i else '#4ecdc4'
            scale = 'transform:scale(1.2);' if highlight_agent == i else ''
            agents_html += f'<div id="tools-agent-{i}" style="position:absolute;left:{x}px;top:{y}px;width:60px;height:60px;background:{color};border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;{scale}">A{i+1}</div>'
            
            # Connection from agent center to orchestrator center
            agent_center_x = x + 30
            agent_center_y = y + 30
            orch_center_x = orch_x + 40
            orch_center_y = orch_y + 40
            
            dx = orch_center_x - agent_center_x
            dy = orch_center_y - agent_center_y
            length = (dx**2 + dy**2)**0.5
            angle_deg = __import__('math').atan2(dy, dx) * 180 / 3.14159
            
            connections += f'<div style="position:absolute;left:{agent_center_x}px;top:{agent_center_y}px;width:{length}px;height:3px;background:#666;transform-origin:0 50%;transform:rotate({angle_deg}deg);"></div>'
        
        return f"""
        <div style='text-align:center;padding:20px;border:2px solid #ddd;border-radius:10px;background:#f9f9f9'>
            <h3>🛠️ Agents as Tools Architecture</h3>
            <p style='text-align:center;font-size:16px;margin:10px 0;'>Central orchestrator coordinates all specialized agents</p>
            <div style='position:relative;height:280px;margin:20px auto;width:500px'>
                {connections}
                {orchestrator_html}
                {agents_html}
            </div>

        </div>
        """
    
    def generate_tools_html_animated(self, highlight_agent):
        return self.generate_tools_html(highlight_agent)
    
    def generate_swarm_html(self, highlight_agent=None):
        count = self.agent_counts['swarm']
        
        # Fixed positions for agents (preserve existing, add new ones)
        if not hasattr(self, 'swarm_positions'):
            self.swarm_positions = []
        
        # Add new positions only for new agents - centered in container
        container_width, container_height = 500, 280
        margin = 80
        while len(self.swarm_positions) < count:
            attempts = 0
            while attempts < 100:
                x = random.randint(margin, container_width - margin - 60)
                y = random.randint(margin, container_height - margin - 60)
                # Check for overlaps with existing positions (70px minimum distance)
                overlap = False
                for ex_x, ex_y in self.swarm_positions:
                    if ((x - ex_x)**2 + (y - ex_y)**2)**0.5 < 70:
                        overlap = True
                        break
                if not overlap:
                    self.swarm_positions.append((x, y))
                    break
                attempts += 1
            else:
                # Grid fallback for reliable non-overlapping placement - centered
                cols = 4
                grid_width = cols * 90
                start_x = (500 - grid_width) / 2 + 45  # Center the grid
                grid_x = start_x + (len(self.swarm_positions) % cols) * 90
                grid_y = 80 + (len(self.swarm_positions) // cols) * 70
                self.swarm_positions.append((grid_x, grid_y))
        
        agents_html = ''
        for i in range(count):
            color = '#e89835' if highlight_agent == i else '#4ecdc4'
            scale = 'transform:scale(1.2);' if highlight_agent == i else ''
            x, y = self.swarm_positions[i]
            agents_html += f'<div id="swarm-agent-{i}" style="position:absolute;left:{x}px;top:{y}px;width:60px;height:60px;background:{color};border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;{scale}">A{i+1}</div>'
        
        return f"""
        <div style='text-align:center;padding:20px;border:2px solid #ddd;border-radius:10px;background:#f9f9f9'>
            <h3>🐝 Swarm Architecture</h3>
            <p style='text-align:center;font-size:16px;margin:10px 0;'>Agents communicate freely and self-organize</p>
            <div style='position:relative;height:280px;margin:20px auto;width:500px'>
                {agents_html}
            </div>

        </div>
        """
    
    def generate_graph_html(self, highlight_agent=None, highlight_edge=None):
        count = self.agent_counts['graph']
        agents_html = ''
        connections = ''
        
        for i in range(count):
            color = '#e89835' if highlight_agent == i else '#4ecdc4'
            scale = 'transform:scale(1.2);' if highlight_agent == i else ''
            # Centered positions for graph nodes
            positions = [(190,80),(340,50),(490,80),(140,150),(290,130),(440,150),(240,200),(390,200)]
            x, y = positions[i] if i < len(positions) else (140 + i*120, 100)
            agents_html += f'<div id="graph-agent-{i}" style="position:absolute;left:{x}px;top:{y}px;width:60px;height:60px;background:{color};border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;{scale}">A{i+1}</div>'
        
        # Use the same connection logic as the traversal
        pairs = self.get_graph_pairs(count)
        
        for s,e in pairs:
            if s < count and e < count:
                # Use same centered positions as above
                positions = [(190,80),(340,50),(490,80),(140,150),(290,130),(440,150),(240,200),(390,200)]
                x1,y1 = positions[s] if s < len(positions) else (140+s*120,100)
                x2,y2 = positions[e] if e < len(positions) else (140+e*120,100)
                dx,dy = x2-x1, y2-y1
                length = (dx**2+dy**2)**0.5
                angle = __import__('math').atan2(dy,dx)*180/__import__('math').pi
                
                # Highlight edge if it matches the current animation edge
                is_highlighted = highlight_edge and ((s, e) == highlight_edge or (e, s) == highlight_edge)
                line_color = '#e89835' if is_highlighted else '#666'
                line_width = '5px' if is_highlighted else '3px'
                
                connections += f'<div style="position:absolute;left:{x1+30}px;top:{y1+30}px;width:{length}px;height:{line_width};background:{line_color};transform-origin:0 50%;transform:rotate({angle}deg);"></div>'
        
        return f"""
        <div style='text-align:center;padding:20px;border:2px solid #ddd;border-radius:10px;background:#f9f9f9'>
            <h3>🗺️ Graph Architecture</h3>
            <p style='text-align:center;font-size:16px;margin:10px 0;'>Agents connected in a complex network with cycles and branches</p>
            <div style='position:relative;height:280px;margin:20px auto;width:500px'>
                {connections}
                {agents_html}
            </div>

        </div>
        """
    
    def generate_flow_html(self, highlight_agent=None):
        count = self.agent_counts['flow']
        agents_html = ''
        arrows = ''
        
        # Dynamic container width to accommodate all agents
        fixed_spacing = 110
        min_container_width = 500
        total_width = count * 60 + (count - 1) * 50  # agents + spacing between them
        container_width = max(min_container_width, total_width + 100)  # Add padding
        start_x = (container_width - total_width) / 2
        max_visible_width = container_width
        
        for i in range(count):
            color = '#e89835' if highlight_agent == i else '#4ecdc4'
            scale = 'transform:scale(1.2);' if highlight_agent == i else ''
            x = start_x + i * fixed_spacing
            y = 140
            
            # Only show nodes that fit within the widget box
            if x + 60 <= max_visible_width:
                agents_html += f'<div id="flow-agent-{i}" style="position:absolute;left:{x}px;top:{y}px;width:60px;height:60px;background:{color};border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;{scale}">A{i+1}</div>'
                
                if i < count - 1 and x + fixed_spacing + 60 <= max_visible_width:
                    arrow_x = x + 80
                    arrow_y = y + 20
                    arrows += f'<div style="position:absolute;left:{arrow_x}px;top:{arrow_y}px;color:#666;font-size:20px;">→</div>'
        
        return f"""
        <div style='text-align:center;padding:20px;border:2px solid #ddd;border-radius:10px;background:#f9f9f9'>
            <h3>➡️ Structured Flow Architecture</h3>
            <p style='text-align:center;font-size:16px;margin:10px 0;'>Agents process tasks in sequential stages</p>
            <div style='position:relative;height:280px;margin:20px auto;width:{container_width}px;overflow:hidden'>
                {agents_html}
                {arrows}
            </div>

        </div>
        """
    
    def render(self):
        arch = self.get_current_arch()
        add_btn = {
            'tools': self.add_tools_btn,
            'swarm': self.add_swarm_btn, 
            'graph': self.add_graph_btn, 
            'flow': self.add_flow_btn
        }[arch]
        
        remove_btn = {
            'tools': self.remove_tools_btn,
            'swarm': self.remove_swarm_btn, 
            'graph': self.remove_graph_btn, 
            'flow': self.remove_flow_btn
        }[arch]
        
        controls = widgets.HBox([self.arch_selector, add_btn, remove_btn, self.play_animation_btn])
        
        with self.output:
            self.output.clear_output(wait=True)
            if arch == 'tools':
                display(HTML(self.generate_tools_html()))
            elif arch == 'swarm':
                display(HTML(self.generate_swarm_html()))
            elif arch == 'graph':
                display(HTML(self.generate_graph_html()))
            else:
                display(HTML(self.generate_flow_html()))
        
        display(controls)
        display(self.output)

