import os
import smtplib
from email.mime.text import MIMEText

from django.utils.html import escape
from loguru import logger


class MailTemplate(object):
    notify_blogger = """
        <table style="width: 99.8%;height:99.8% ">
           <tbody>
            <tr>
             <td>
              <div style="border-radius: 10px 10px 10px 10px;font-size:13px;color: #555555;width: 666px;font-family:'Century Gothic','Trebuchet MS','Hiragino Sans GB',微软雅黑,'Microsoft Yahei',Tahoma,Helvetica,Arial,'SimSun',sans-serif;margin:50px auto;border:1px solid #eee;max-width:100%;background: #ffffff repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 1px 5px rgba(0, 0, 0, 0.15);">
               <div style="width:100%;background:#49BDAD;color:#ffffff;border-radius: 10px 10px 0 0;background-image: -moz-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));background-image: -webkit-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));height: 66px;">
                <p style="font-size:15px;word-break:break-all;padding: 23px 32px;margin:0;background-color: hsla(0,0%,100%,.4);border-radius: 10px 10px 0 0;">您的<a style="text-decoration:none;color: #ffffff;" href="{site_url}"> 杨学峰博客 </a>上有新的评论啦！ </p>
               </div>
               <div style="margin:40px auto;width:90%">
                <p>{nickname} 发表评论：</p>
                <div style="background: #fafafa repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 2px 5px rgba(0, 0, 0, 0.15);margin:20px 0px;padding:15px;border-radius:5px;font-size:14px;color:#555555;">{comment}</div>
                <p><a style="text-decoration:none; color:#12addb" href="{target_url}{anchor}" target="_blank">[查看评论]</a></p>
               </div>
              </div> </td>
            </tr>
           </tbody>
          </table>
        </body>
    """

    notify_parent_user = """
        <table style="width: 99.8%;height:99.8% ">
           <tbody>
            <tr>
             <td>
              <div style="border-radius: 10px 10px 10px 10px;font-size:13px;color: #555555;width: 666px;font-family:'Century Gothic','Trebuchet MS','Hiragino Sans GB',微软雅黑,'Microsoft Yahei',Tahoma,Helvetica,Arial,'SimSun',sans-serif;margin:50px auto;border:1px solid #eee;max-width:100%;background: #ffffff repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 1px 5px rgba(0, 0, 0, 0.15);">
               <div style="width:100%;background:#49BDAD;color:#ffffff;border-radius: 10px 10px 0 0;background-image: -moz-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));background-image: -webkit-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));height: 66px;">
                <p style="font-size:15px;word-break:break-all;padding: 23px 32px;margin:0;background-color: hsla(0,0%,100%,.4);border-radius: 10px 10px 0 0;">您在<a style="text-decoration:none;color: #ffffff;" href="{site_url}"> 杨学峰博客 </a>上的留言有新回复啦！ </p>
               </div>
               <div style="margin:40px auto;width:90%">
                <p>{parent_user} 同学，您曾在文章上发表评论：</p>
                <div style="background: #fafafa repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 2px 5px rgba(0, 0, 0, 0.15);margin:20px 0px;padding:15px;border-radius:5px;font-size:14px;color:#555555;">{parent_comment}</div>
                <p>{comment_user} 给您的回复如下：</p>
                <div style="background: #fafafa repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 2px 5px rgba(0, 0, 0, 0.15);margin:20px 0px;padding:15px;border-radius:5px;font-size:14px;color:#555555;">{comment}</div>
                <p>您可以点击 <a style="text-decoration:none; color:#12addb" href="{target_url}{anchor}">查看回复的完整內容 </a>，欢迎再次光临 <a style="text-decoration:none; color:#12addb" href="{site_url}"> 杨学峰博客 </a>。</p>
               </div>
              </div> </td>
            </tr>
           </tbody>
        </table>
    """

    notify_pending_comment = """
        <table style="width: 99.8%;height:99.8% ">
           <tbody>
            <tr>
             <td>
              <div style="border-radius: 10px 10px 10px 10px;font-size:13px;color: #555555;width: 666px;font-family:'Century Gothic','Trebuchet MS','Hiragino Sans GB',微软雅黑,'Microsoft Yahei',Tahoma,Helvetica,Arial,'SimSun',sans-serif;margin:50px auto;border:1px solid #eee;max-width:100%;background: #ffffff repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 1px 5px rgba(0, 0, 0, 0.15);">
               <div style="width:100%;background:#49BDAD;color:#ffffff;border-radius: 10px 10px 0 0;background-image: -moz-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));background-image: -webkit-linear-gradient(0deg, rgb(67, 198, 184), rgb(255, 209, 244));height: 66px;">
                <p style="font-size:15px;word-break:break-all;padding: 23px 32px;margin:0;background-color: hsla(0,0%,100%,.4);border-radius: 10px 10px 0 0;">您的<a style="text-decoration:none;color: #ffffff;" href="{site_url}"> 杨学峰博客 </a>上有新的评论待审核！ </p>
               </div>
               <div style="margin:40px auto;width:90%">
                <p>{nickname} 发表评论：</p>
                <div style="background: #fafafa repeating-linear-gradient(-45deg,#fff,#fff 1.125rem,transparent 1.125rem,transparent 2.25rem);box-shadow: 0 2px 5px rgba(0, 0, 0, 0.15);margin:20px 0px;padding:15px;border-radius:5px;font-size:14px;color:#555555;">{comment}</div>
                <p>命中规则：{reason}</p>
                <p>评论位置：<a style="text-decoration:none; color:#12addb" href="{target_url}" target="_blank">{target_url}</a></p>
                <p><a style="text-decoration:none; color:#12addb" href="{review_url}" target="_blank">[前往后台审核]</a></p>
               </div>
              </div> </td>
            </tr>
           </tbody>
          </table>
    """


def render_mail(template, **kwargs):
    safe = {
        key: escape(value) if isinstance(value, str) else value
        for key, value in kwargs.items()
    }
    return template.format(**safe)


class SendEmailClient(object):
    def __init__(self):
        self.mail_host = "smtp.qq.com"  # 邮件服务器
        self.send_user = "yxfblog@qq.com"  # 发送方信息
        self.sender = "yxfblog@qq.com"  # 发送方邮箱
        self.mail_pass = os.getenv("MAIL_PASSWORD", "")  # 邮箱密码或授权码

    def send_email(self, subject, receivers, mail_body):
        if not self.mail_pass:
            error = "MAIL_PASSWORD 未配置"
            logger.error(
                "邮件发送失败 subject={} receivers={} error={}",
                subject,
                receivers,
                error,
            )
            return False, error
        message = MIMEText(mail_body, _subtype="html", _charset="utf-8")
        message["Subject"] = subject
        message["From"] = self.send_user
        message["To"] = ",".join(receivers)
        smtp_obj = None
        try:
            smtp_obj = smtplib.SMTP_SSL(self.mail_host, 465, timeout=10)
            smtp_obj.login(self.sender, self.mail_pass)
            smtp_obj.sendmail(self.sender, receivers, message.as_string())
            smtp_obj.quit()
            logger.info("邮件发送成功 subject={} receivers={}", subject, receivers)
            return True, ""
        except Exception as exc:
            logger.exception(
                "邮件发送失败 subject={} receivers={} error={}", subject, receivers, exc
            )
            if smtp_obj is not None:
                try:
                    smtp_obj.quit()
                except Exception:
                    pass
            return False, str(exc)
