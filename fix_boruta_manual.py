import os

TEMPLATES_DIR = '/home/haha/code/Graduate_Design/web_app/templates'

render_script = """
{% block scripts %}
<script>
    if (typeof echarts !== 'undefined' && typeof document.getElementById('chart-container') !== 'undefined') {
        var resultData = {{ model_result | safe }};
        var tableHtml = '<table class="table table-dark table-striped table-bordered table-hover mt-4 text-center"><thead><tr><th>模型</th><th>Accuracy</th><th>Precision</th><th>F1-Score</th><th>AUC</th><th>TPR</th><th>FPR</th><th>Run Time (s)</th></tr></thead><tbody>';
        var models = [], accuracies = [], precisions = [], f1s = [];

        resultData.forEach(function(row) {
            tableHtml += '<tr><td>' + row.model + '</td><td>' + parseFloat(row.accuracy).toFixed(4) + '</td><td>' + parseFloat(row.precision).toFixed(4) + '</td><td>' + parseFloat(row.f1).toFixed(4) + '</td><td>' + parseFloat(row.auc).toFixed(4) + '</td><td>' + parseFloat(row.TPR).toFixed(4) + '</td><td>' + parseFloat(row.FPR).toFixed(4) + '</td><td>' + parseFloat(row.run_time).toFixed(4) + '</td></tr>';
            models.push(row.model);
            accuracies.push(parseFloat(row.accuracy));
            precisions.push(parseFloat(row.precision));
            f1s.push(parseFloat(row.f1));
        });
        tableHtml += '</tbody></table>';
        document.getElementById('table-container').innerHTML = tableHtml;

        var chartDom = document.getElementById('chart-container');
        chartDom.style.height = '400px';
        var myChart = echarts.init(chartDom, 'dark');
        var option = {
            backgroundColor: 'transparent',
            title: { text: '模型性能对比图', textStyle: { color: '#00f0ff' } },
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            legend: { data: ['Accuracy', 'Precision', 'F1-Score'], textStyle: { color: '#c9d1d9' } },
            grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
            xAxis: { type: 'category', data: models, axisLabel: { color: '#c9d1d9' } },
            yAxis: { type: 'value', min: 0.5, max: 1.0, axisLabel: { color: '#c9d1d9' } },
            series: [
                { name: 'Accuracy', type: 'bar', data: accuracies, itemStyle: { color: '#00f0ff' } },
                { name: 'Precision', type: 'bar', data: precisions, itemStyle: { color: '#39ff14' } },
                { name: 'F1-Score', type: 'bar', data: f1s, itemStyle: { color: '#ffb000' } }
            ]
        };
        myChart.setOption(option);
        window.addEventListener('resize', function() { myChart.resize(); });
    }
</script>
{% endblock %}
"""

for target in ['boruta_ML_doh.html', 'feature_LT_doh.html']:
    target_file = os.path.join(TEMPLATES_DIR, target)
    with open(target_file, 'r') as f:
        content = f.read()
    
    if '{% block scripts %}' not in content:
        content = content + "\n" + render_script
        with open(target_file, 'w') as f:
            f.write(content)
        print(f"Fixed {target}")

