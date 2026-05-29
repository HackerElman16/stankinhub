/* ==========================================================================
   StankinHub Analytics Charts (Pure Canvas, No external libraries)
   ========================================================================== */

const AdminCharts = {
    /**
     * Renders a premium horizontal bar chart on Canvas for direction distribution
     * stats: { 'И': 5, 'М': 3, 'А': 4, 'К': 2, 'Э': 6 }
     */
    renderDirectionDistribution(stats) {
        const canvas = document.getElementById('direction-distribution-canvas');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        
        // Handle High DPI displays
        const dpr = window.devicePixelRatio || 1;
        const width = 450;
        const height = 300;
        
        canvas.width = width * dpr;
        canvas.height = height * dpr;
        canvas.style.width = `${width}px`;
        canvas.style.height = `${height}px`;
        
        ctx.scale(dpr, dpr);
        ctx.clearRect(0, 0, width, height);

        // Core config
        const keys = Object.keys(stats);
        const values = Object.values(stats);
        const maxVal = Math.max(...values, 1); // Avoid division by zero

        const paddingLeft = 60;
        const paddingRight = 40;
        const paddingTop = 30;
        const paddingBottom = 20;
        
        const chartWidth = width - paddingLeft - paddingRight;
        const chartHeight = height - paddingTop - paddingBottom;
        const barHeight = 28;
        const gap = 20;

        // Custom label resolver
        const labelResolver = {
            'И': 'ИТ (ИДБ)',
            'М': 'Маш (МДБ)',
            'А': 'Авто (АДБ)',
            'К': 'Комп (КДБ)',
            'Э': 'Экон (ЭДБ)'
        };

        const colors = {
            'И': '#4149f2',
            'М': '#dc2626',
            'А': '#0891b2',
            'К': '#7c3aed',
            'Э': '#059669'
        };

        // Render bars
        keys.forEach((key, idx) => {
            const val = stats[key] || 0;
            const percentage = val / maxVal;
            const currentBarWidth = Math.max(percentage * chartWidth, 8); // Minimum bar visual width

            const x = paddingLeft;
            const y = paddingTop + idx * (barHeight + gap);

            // 1. Draw labels text
            ctx.fillStyle = '#1d1d21';
            ctx.font = '600 12px Inter, sans-serif';
            ctx.textAlign = 'right';
            ctx.fillText(labelResolver[key] || key, x - 12, y + barHeight / 2 + 4);

            // 2. Draw background tracks
            ctx.fillStyle = '#f1f1f6';
            ctx.beginPath();
            ctx.roundRect(x, y, chartWidth, barHeight, 6);
            ctx.fill();

            // 3. Draw colored progress bars
            ctx.fillStyle = colors[key] || '#6b7280';
            ctx.beginPath();
            ctx.roundRect(x, y, currentBarWidth, barHeight, 6);
            ctx.fill();

            // 4. Draw count values
            ctx.fillStyle = '#ffffff';
            ctx.font = 'bold 11px JetBrains Mono, monospace';
            ctx.textAlign = 'left';
            if (currentBarWidth > 25) {
                ctx.fillText(val, x + 10, y + barHeight / 2 + 4);
            } else {
                ctx.fillStyle = '#626272';
                ctx.fillText(val, x + currentBarWidth + 8, y + barHeight / 2 + 4);
            }
        });

        // Draw visual vertical grid line
        ctx.strokeStyle = '#e6e6f0';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(paddingLeft, paddingTop - 10);
        ctx.lineTo(paddingLeft, height - paddingBottom - 10);
        ctx.stroke();
    }
};
