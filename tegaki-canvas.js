// Tegaki Canvas - Improved drawing logic based on tegaki-webcanvas
class TegakiCanvas {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.strokes = [];
        this.currentStroke = [];
        this.isDrawing = false;
        this.isLocked = false;
        this.firstPointTime = null;
        
        // Canvas scaling
        const rect = canvas.getBoundingClientRect();
        this.scaleX = canvas.width / rect.width;
        this.scaleY = canvas.height / rect.height;
        
        this.setupCanvas();
        this.initEventListeners();
    }
    
    setupCanvas() {
        this.ctx.lineWidth = 3;
        this.ctx.lineCap = 'round';
        this.ctx.lineJoin = 'round';
        this.ctx.strokeStyle = '#374151';
        this.clear();
    }
    
    initEventListeners() {
        // Mouse events
        this.canvas.addEventListener('mousedown', (e) => this.onPointerDown(e));
        this.canvas.addEventListener('mousemove', (e) => this.onPointerMove(e));
        this.canvas.addEventListener('mouseup', (e) => this.onPointerUp(e));
        
        // Touch events
        this.canvas.addEventListener('touchstart', (e) => {
            e.preventDefault();
            const touch = e.touches[0];
            this.onPointerDown(touch);
        });
        
        this.canvas.addEventListener('touchmove', (e) => {
            e.preventDefault();
            const touch = e.touches[0];
            this.onPointerMove(touch);
        });
        
        this.canvas.addEventListener('touchend', (e) => {
            e.preventDefault();
            this.onPointerUp(e);
        });
    }
    
    getRelativePosition(event) {
        const rect = this.canvas.getBoundingClientRect();
        const x = Math.round((event.clientX - rect.left) * this.scaleX);
        const y = Math.round((event.clientY - rect.top) * this.scaleY);
        return { x, y };
    }
    
    onPointerDown(event) {
        if (this.isLocked) return;
        
        this.isDrawing = true;
        this.currentStroke = [];
        this.firstPointTime = Date.now();
        
        const pos = this.getRelativePosition(event);
        const point = {
            x: pos.x,
            y: pos.y,
            timestamp: 0
        };
        
        this.currentStroke.push(point);
        this.ctx.beginPath();
        this.ctx.moveTo(pos.x, pos.y);
    }
    
    onPointerMove(event) {
        if (!this.isDrawing || this.isLocked) return;
        
        const pos = this.getRelativePosition(event);
        const point = {
            x: pos.x,
            y: pos.y,
            timestamp: Date.now() - this.firstPointTime
        };
        
        this.currentStroke.push(point);
        this.ctx.lineTo(pos.x, pos.y);
        this.ctx.stroke();
    }
    
    onPointerUp(event) {
        if (!this.isDrawing || this.isLocked) return;
        
        this.isDrawing = false;
        
        if (this.currentStroke.length > 0) {
            // Auto smooth stroke
            this.smoothStroke(this.currentStroke);
            
            // Always add as new stroke - don't merge or replace
            this.strokes.push([...this.currentStroke]);
            
            this.currentStroke = [];
            this.redraw();
            
            // Trigger real-time recognition
            if (this.onStrokeComplete) {
                this.onStrokeComplete();
            }
        }
    }
    
    // Smooth stroke using simple algorithm
    smoothStroke(stroke) {
        if (stroke.length < 3) return;
        
        for (let i = 1; i < stroke.length - 1; i++) {
            const prev = stroke[i - 1];
            const curr = stroke[i];
            const next = stroke[i + 1];
            
            // Simple smoothing: average with neighbors
            curr.x = (prev.x + curr.x + next.x) / 3;
            curr.y = (prev.y + curr.y + next.y) / 3;
        }
    }
    
    // Redraw all strokes
    redraw() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.ctx.fillStyle = '#ffffff';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        this.ctx.strokeStyle = '#374151';
        this.ctx.lineWidth = 3;
        
        for (const stroke of this.strokes) {
            if (stroke.length === 0) continue;
            
            this.ctx.beginPath();
            this.ctx.moveTo(stroke[0].x, stroke[0].y);
            
            for (let i = 1; i < stroke.length; i++) {
                this.ctx.lineTo(stroke[i].x, stroke[i].y);
            }
            
            this.ctx.stroke();
        }
    }
    
    // Clear canvas
    clear() {
        this.strokes = [];
        this.currentStroke = [];
        this.ctx.fillStyle = '#ffffff';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    }
    
    // Revert last stroke
    revertStroke() {
        if (this.strokes.length > 0) {
            this.strokes.pop();
            this.redraw();
            return true;
        }
        return false;
    }
    
    // Smooth all strokes
    smoothAllStrokes() {
        for (const stroke of this.strokes) {
            this.smoothStroke(stroke);
        }
        this.redraw();
    }
    
    // Replay animation
    replay(speed = 50) {
        if (this.isLocked || this.strokes.length === 0) return;
        
        this.setLocked(true);
        this.clear();
        
        let strokeIndex = 0;
        let pointIndex = 0;
        
        const animate = () => {
            if (strokeIndex >= this.strokes.length) {
                this.setLocked(false);
                this.redraw();
                return;
            }
            
            const stroke = this.strokes[strokeIndex];
            if (pointIndex >= stroke.length) {
                strokeIndex++;
                pointIndex = 0;
                setTimeout(animate, speed * 2); // Pause between strokes
                return;
            }
            
            const point = stroke[pointIndex];
            
            if (pointIndex === 0) {
                this.ctx.beginPath();
                this.ctx.moveTo(point.x, point.y);
            } else {
                this.ctx.lineTo(point.x, point.y);
                this.ctx.stroke();
            }
            
            pointIndex++;
            setTimeout(animate, speed);
        };
        
        animate();
    }
    
    // Export to PNG data URL
    toPNG() {
        return this.canvas.toDataURL('image/png');
    }
    
    // Export to XML format (Tegaki format)
    toXML() {
        let xml = '<?xml version="1.0" encoding="UTF-8"?>\n';
        xml += '<character>\n';
        xml += '  <utf8>?</utf8>\n';
        xml += '  <writing>\n';
        
        for (const stroke of this.strokes) {
            xml += '    <stroke>\n';
            for (const point of stroke) {
                xml += `      <point x="${point.x}" y="${point.y}"`;
                if (point.timestamp !== undefined) {
                    xml += ` timestamp="${point.timestamp}"`;
                }
                xml += ' />\n';
            }
            xml += '    </stroke>\n';
        }
        
        xml += '  </writing>\n';
        xml += '</character>';
        
        return xml;
    }
    
    // Export to S-expression format
    toSexp() {
        let sexp = '(character\n';
        sexp += '  (utf8 "?")\n';
        sexp += '  (writing\n';
        
        for (const stroke of this.strokes) {
            sexp += '    (stroke\n';
            for (const point of stroke) {
                sexp += `      (${point.x} ${point.y})\n`;
            }
            sexp += '    )\n';
        }
        
        sexp += '  )\n';
        sexp += ')';
        
        return sexp;
    }
    
    // Get strokes in format compatible with backend
    getStrokes() {
        return this.strokes.map(stroke => 
            stroke.map(point => [point.x, point.y])
        );
    }
    
    // Set locked state
    setLocked(locked) {
        this.isLocked = locked;
        this.canvas.style.cursor = locked ? 'not-allowed' : 'crosshair';
    }
    
    // Check if canvas has content
    hasContent() {
        return this.strokes.length > 0;
    }
}
