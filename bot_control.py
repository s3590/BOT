import json
import os
import subprocess
import signal
from flask import Blueprint, jsonify, request
from flask_cors import cross_origin

bot_control_bp = Blueprint('bot_control', __name__)

BOT_STATE_FILE = '/home/ubuntu/bot_project/bot_state.json'
BOT_SCRIPT_PATH = '/home/ubuntu/bot_project/src/bot_1.py'

# متغير لتخزين معرف العملية
bot_process = None

def load_bot_state():
    print("DEBUG (bot_control): Attempting to load bot state...")
    """تحميل حالة البوت من الملف"""
    try:
        if os.path.exists(BOT_STATE_FILE):
            with open(BOT_STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                'running': False,
                'selected_pairs': [],
                'selected_timeframes': [],
                'chat_id': 1602450100,
                'twelve_data_api_key': '2a27063609d34a69a04640da04bf5ded'
            }
    except Exception as e:
        print(f"خطأ في تحميل حالة البوت: {e}")
        return {
            'running': False,
            'selected_pairs': [],
            'selected_timeframes': [],
                'chat_id': 1602450100,
            'twelve_data_api_key': '2a27063609d34a69a04640da04bf5ded'
        }

def save_bot_state(state):
    print("DEBUG (bot_control): Attempting to save bot state...")
    """حفظ حالة البوت في الملف"""
    try:
        with open(BOT_STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"خطأ في حفظ حالة البوت: {e}")
        return False

@bot_control_bp.route('/status', methods=['GET'])
@cross_origin()
def get_bot_status():
    """الحصول على حالة البوت الحالية"""
    try:
        state = load_bot_state()
        
        # التحقق من حالة العملية
        global bot_process
        is_process_running = False
        if bot_process and bot_process.poll() is None:
            is_process_running = True
        
        return jsonify({
            'success': True,
            'data': {
                'running': state.get('running', False),
                'process_running': is_process_running,
                'selected_pairs': state.get('selected_pairs', []),
                'selected_timeframes': state.get('selected_timeframes', []),
                'chat_id': state.get('chat_id', 7999155620)
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'خطأ في الحصول على حالة البوت: {str(e)}'
        }), 500

@bot_control_bp.route('/start', methods=['POST'])
@cross_origin()
def start_bot():
    """تشغيل البوت"""
    try:
        global bot_process
        
        # التحقق من أن البوت ليس يعمل بالفعل
        if bot_process and bot_process.poll() is None:
            return jsonify({
                'success': False,
                'error': 'البوت يعمل بالفعل'
            }), 400
        
        # تشغيل البوت
        bot_process = subprocess.Popen([
            '/home/ubuntu/bot_project/bot_web_interface/venv/bin/python', BOT_SCRIPT_PATH
        ], cwd='/home/ubuntu/bot_project')
        
        # تحديث حالة البوت
        state = load_bot_state()
        state['running'] = True
        save_bot_state(state)
        
        return jsonify({
            'success': True,
            'message': 'تم تشغيل البوت بنجاح',
            'process_id': bot_process.pid
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'خطأ في تشغيل البوت: {str(e)}'
        }), 500

@bot_control_bp.route('/stop', methods=['POST'])
@cross_origin()
def stop_bot():
    """إيقاف البوت"""
    try:
        global bot_process
        
        # إيقاف العملية إذا كانت تعمل
        if bot_process and bot_process.poll() is None:
            bot_process.terminate()
            bot_process.wait(timeout=10)  # انتظار 10 ثوان للإغلاق الطبيعي
            if bot_process.poll() is None:
                bot_process.kill()  # إجبار الإغلاق إذا لم يتم الإغلاق طبيعياً
        
        # تحديث حالة البوت
        state = load_bot_state()
        state['running'] = False
        save_bot_state(state)
        
        bot_process = None
        
        return jsonify({
            'success': True,
            'message': 'تم إيقاف البوت بنجاح'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'خطأ في إيقاف البوت: {str(e)}'
        }), 500

@bot_control_bp.route('/pairs', methods=['GET'])
@cross_origin()
def get_available_pairs():
    """الحصول على قائمة الأزواج المتاحة"""
    pairs = [
        "EUR/USD", "AED/CNY", "USD/JPY", "USD/CHF", "AUD/USD", "USD/CAD",
        "EUR/JPY", "AUD/JPY", "CHF/JPY", "EUR/CHF", "AUD/CHF", "CAD/CHF",
        "EUR/AUD", "EUR/CAD", "AUD/CAD", "AUD/NZD", "CAD/JPY"
    ]
    
    state = load_bot_state()
    selected_pairs = state.get('selected_pairs', [])
    
    return jsonify({
        'success': True,
        'data': {
            'available_pairs': pairs,
            'selected_pairs': selected_pairs
        }
    })

@bot_control_bp.route('/pairs', methods=['POST'])
@cross_origin()
def update_selected_pairs():
    """تحديث الأزواج المختارة"""
    try:
        data = request.get_json()
        selected_pairs = data.get('selected_pairs', [])
        
        state = load_bot_state()
        state['selected_pairs'] = selected_pairs
        
        if save_bot_state(state):
            return jsonify({
                'success': True,
                'message': 'تم تحديث الأزواج المختارة بنجاح',
                'selected_pairs': selected_pairs
            })
        else:
            return jsonify({
                'success': False,
                'error': 'خطأ في حفظ الأزواج المختارة'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'خطأ في تحديث الأزواج: {str(e)}'
        }), 500

@bot_control_bp.route('/timeframes', methods=['GET'])
@cross_origin()
def get_available_timeframes():
    """الحصول على قائمة الفريمات المتاحة"""
    timeframes = ["1min", "5min", "15min"]
    
    state = load_bot_state()
    selected_timeframes = state.get('selected_timeframes', [])
    
    return jsonify({
        'success': True,
        'data': {
            'available_timeframes': timeframes,
            'selected_timeframes': selected_timeframes
        }
    })

@bot_control_bp.route('/timeframes', methods=['POST'])
@cross_origin()
def update_selected_timeframes():
    """تحديث الفريمات المختارة"""
    try:
        data = request.get_json()
        selected_timeframes = data.get('selected_timeframes', [])
        
        state = load_bot_state()
        state['selected_timeframes'] = selected_timeframes
        
        if save_bot_state(state):
            return jsonify({
                'success': True,
                'message': 'تم تحديث الفريمات المختارة بنجاح',
                'selected_timeframes': selected_timeframes
            })
        else:
            return jsonify({
                'success': False,
                'error': 'خطأ في حفظ الفريمات المختارة'
            }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'خطأ في تحديث الفريمات: {str(e)}'
        }), 500

