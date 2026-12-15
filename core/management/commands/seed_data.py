"""Load categories, toles, FAQs and clearly-labelled DEMO data.

    python3 manage.py seed_data            # add anything missing
    python3 manage.py seed_data --reset    # delete previous demo issues first
    python3 manage.py seed_data --no-demo  # only categories, toles and FAQs

Everything created for demonstration has is_demo=True and shows a "Demo" label.
Toles are generic placeholders: rename or replace them in the admin.
"""
import random
from datetime import timedelta
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from core.models import FAQ
from issues.models import Category, Issue, IssueMedia, IssueUpdate, Status, Tole
from issues.services import STATUS_TEXT, save_media
from representatives.models import Representative, RepresentativeResponse

User = get_user_model()

CATEGORIES = [
    ('road', 'सडक/बाटो', 'Roads & paths', 'ti-road', '#E9704A'),
    ('water', 'खानेपानी', 'Drinking water', 'ti-droplet', '#2F6FD0'),
    ('electricity', 'बिजुली', 'Electricity', 'ti-bolt', '#D98E00'),
    ('education', 'शिक्षा/विद्यालय', 'Education & schools', 'ti-school', '#7A55D6'),
    ('health', 'स्वास्थ्य', 'Health', 'ti-heartbeat', '#D6455D'),
    ('agriculture', 'कृषि', 'Agriculture', 'ti-plant-2', '#1B8F62'),
    ('irrigation', 'सिँचाइ', 'Irrigation', 'ti-ripple', '#0F8B8D'),
    ('bridge', 'पुल/झोलुङ्गे पुल', 'Bridges', 'ti-bridge', '#8A6D3B'),
    ('transport', 'यातायात', 'Transport', 'ti-bus', '#5B6BD6'),
    ('internet', 'इन्टरनेट/सञ्चार', 'Internet & telecom', 'ti-wifi', '#0EA5C6'),
    ('waste', 'फोहोरमैला', 'Waste & sanitation', 'ti-trash', '#7C8A3A'),
    ('infrastructure', 'सार्वजनिक भवन', 'Public buildings', 'ti-building-community', '#B5446E'),
    ('governance', 'सेवा प्रवाह', 'Public services', 'ti-building-bank', '#3B4A8F'),
    ('other', 'अन्य', 'Other', 'ti-dots-circle-horizontal', '#5D6486'),
]

# Baiteshwor-4 toles. Add each tole's latitude/longitude in the admin (Issues → Toles) to place it on the map.
TOLES = [
    ('बगर', 'Bagar'),
    ('चोरपुर', 'Chorpur'),
    ('झगरपुर', 'Jhagarpur'),
    ('बगालेगाउँ', 'Bagalegau'),
    ('पोखरे', 'Pokhare'),
    ('सानो टोखरी', 'Sano Tokhari'),
    ('हिटी', 'Hiti'),
    ('उन्यचौर', 'Unyachaur'),
    ('सिस्नेरी', 'Sisneri'),
    ('कुडार', 'Kudar'),
    ('देउराली', 'Deurali'),
    ('ज्यामिरे', 'Jyamire'),
    ('खरीखानी', 'Kharikhani'),
    ('पेट्रोल पम्प टोड्के', 'Petrol Pump Todke'),
    ('सानी मझुवा', 'Sani Majuwa'),
    ('ठूलचौर', 'Thulchaur'),
    ('सिमचौर', 'Simchaur'),
    ('फाप्लु', 'Faplu'),
    ('सिद्धकोठान', 'Siddhakothan'),
    ('हनुमन्ते', 'Hanumante'),
]
# Placeholder names used by earlier versions; seed_data replaces them with the real toles above.
OLD_PLACEHOLDER_TOLES = ['माथिल्लो टोल', 'तल्लो टोल', 'बजार क्षेत्र', 'विद्यालय टोल', 'मन्दिर टोल', 'खोला किनार']
# Demo issues are spread around the ward centre (lat, lng offsets) since real toles have no coordinates yet.
DEMO_SPREAD = [(0.006, -0.004), (-0.005, 0.003), (0.001, 0.001), (0.004, 0.006), (-0.003, -0.006), (-0.007, 0.006)]

FAQS = [
    ('रिपोर्ट गर्न खाता चाहिन्छ?', 'Do I need an account to report?',
     'चाहिँदैन। फोन नम्बर र नामसहित खाता बिना पनि रिपोर्ट गर्न सकिन्छ। खाता बनाउँदा सबै रिपोर्ट र सूचना एकै ठाउँमा देखिन्छ।',
     'No. You can report with just your name and phone number. An account keeps all your reports and notifications together.'),
    ('मेरो फोन नम्बर सार्वजनिक हुन्छ?', 'Is my phone number public?',
     'हुँदैन। फोन र इमेल केवल समीक्षक र प्रशासकले देख्छन्। चाहनुभए नाम पनि “गोप्य रिपोर्टर” को रूपमा देखाउन सकिन्छ।',
     'No. Phone and email are only visible to moderators and administrators. You can also hide your name and appear as an anonymous reporter.'),
    ('रिपोर्ट कहिले सार्वजनिक हुन्छ?', 'When does my report become public?',
     'समीक्षकले जाँचेर “प्रमाणित” गरेपछि मात्र। थप जानकारी चाहिएमा तपाईंलाई सूचना आउँछ।',
     'Only after a moderator verifies it. If more information is needed you will be notified.'),
    ('रिपोर्टको स्थिति कसरी हेर्ने?', 'How do I follow my report?',
     'रिपोर्ट गरेपछि पाउने ट्र्याकिङ कोड (जस्तै BJ-4-0001) र फोन नम्बरले “रिपोर्ट ट्र्याक” पृष्ठमा हेर्न सकिन्छ।',
     'Use the tracking code you receive (for example BJ-4-0001) and your phone number on the “Track report” page.'),
    ('समस्या समाधान भयो भनेपछि के हुन्छ?', 'What happens when an issue is marked resolved?',
     '“पछि” को फोटो/भिडियो अनिवार्य हुन्छ। रिपोर्टरले समाधान पुष्टि वा असहमति जनाउन सक्छन्; असहमति भए काम फेरि सुरु हुन्छ।',
     'An “after” photo or video is required. The reporter can confirm or dispute the fix; if disputed, the issue goes back in progress.'),
    ('यो कुनै दलसँग सम्बन्धित हो?', 'Is this linked to any political party?',
     'यो मञ्च राष्ट्रिय स्वतन्त्र पार्टीका बैतेश्वर–४ का सभापति बिनोद कुमार दाहालको पहलमा बनेको हो। रिपोर्ट गर्न कुनै दलको सदस्य हुनुपर्दैन; रिपोर्टको प्रमाणीकरण तथ्य र प्रमाणका आधारमा गरिन्छ।',
     'This platform was created on the initiative of Binod Kumar Dahal, Chairperson of the Rastriya Swatantra Party, Baiteshwor-4. You do not need to belong to any party to report; reports are verified on facts and evidence.'),
    ('मेरो सुझाव वा प्रतिक्रिया कसरी पठाउने?', 'How do I send feedback or suggestions?',
     'मेनुको “उम्मेदवार” पृष्ठमा गएर सुझाव, प्रतिक्रिया, सल्लाह वा शुभकामना पठाउन सकिन्छ। नाम र फोन ऐच्छिक छन् र सार्वजनिक हुँदैनन्।',
     'Open the “Candidate” page in the menu to send a suggestion, feedback, advice or good wishes. Name and phone are optional and never public.'),
]

# slug, title, description, status, tole index, priority, households, days ago, has_media_pair, reporter_demo
DEMO_ISSUES = [
    ('road', 'विद्यालय जाने बाटो भत्किएको', 'पहिरोपछि विद्यालय जाने बाटोको एक भाग भत्किएको छ। विद्यार्थीहरू जोखिम मोलेर हिँड्न बाध्य छन्, बर्खामा अझ कठिन हुन्छ।', 'IN_PROGRESS', 3, 'HIGH', 42, 34, False, True),
    ('water', 'सार्वजनिक धारामा पानी नआएको', 'टोलको सार्वजनिक धारामा एक हप्तादेखि पानी आएको छैन। करिब ३० घरधुरीले टाढाको मुहानबाट पानी ल्याउनुपरेको छ।', 'VERIFIED', 0, 'HIGH', 30, 6, False, True),
    ('electricity', 'सडक बत्ती नबलेको', 'बजार क्षेत्रका तीनवटा सडक बत्ती महिनौँदेखि बलेका छैनन्। राति हिँड्न असुरक्षित छ।', 'RESOLVED', 2, 'MEDIUM', 25, 48, True, True),
    ('health', 'स्वास्थ्यचौकीमा आधारभूत औषधि अभाव', 'स्वास्थ्यचौकीमा ज्वरो र पेटसम्बन्धी आधारभूत औषधि प्रायः सकिएको हुन्छ। बिरामीहरू टाढा जानुपर्छ।', 'ACKNOWLEDGED', 1, 'HIGH', 80, 15, False, False),
    ('bridge', 'खोलाको झोलुङ्गे पुलको तार कमजोर', 'झोलुङ्गे पुलको तारमा खिया लागेको र फल्याक खुकुलो देखिन्छ। दैनिक धेरै बालबालिका र किसानले यही पुल तर्छन्।', 'IN_PROGRESS', 5, 'URGENT', 60, 22, False, False),
    ('waste', 'बजारको कुनामा फोहोर थुप्रिएको', 'बजारको कुनामा फोहोर हप्तौँदेखि उठाइएको छैन। दुर्गन्ध र झिँगाको समस्या छ।', 'VERIFIED', 2, 'MEDIUM', 15, 4, False, False),
    ('irrigation', 'सिँचाइ कुलो थुनिएको', 'पहिरोको माटोले सिँचाइ कुलो थुनिएकाले खेतमा पानी पुगेको छैन। रोपाइँ ढिला हुने डर छ।', 'ACKNOWLEDGED', 0, 'HIGH', 18, 12, False, False),
    ('education', 'कक्षाकोठाको छाना चुहिएको', 'बर्खामा दुईवटा कक्षाकोठामा पानी चुहिन्छ। पढाइ प्रभावित हुन्छ र किताब भिज्छन्।', 'RESOLVED', 3, 'MEDIUM', None, 60, True, False),
    ('internet', 'इन्टरनेट सेवा निकै ढिलो', 'टोलमा मोबाइल डेटा र इन्टरनेट सेवा प्रायः चल्दैन। अनलाइन कक्षा र सरकारी सेवा लिन असर परेको छ।', 'VERIFIED', 4, 'LOW', 50, 9, False, False),
    ('transport', 'मुख्य बसबाटोमा ठूला खाल्डा', 'मुख्य बसबाटोमा ठूला खाल्डा परेकाले सवारी साधन ढिला हुन्छन् र दुर्घटनाको जोखिम छ।', 'IN_PROGRESS', 2, 'HIGH', None, 28, False, False),
    ('agriculture', 'मलखाद वितरणमा ढिलाइ', 'रोपाइँको समय आइसक्दा पनि किसानले मलखाद पाएका छैनन्।', 'VERIFIED', 1, 'MEDIUM', 40, 7, False, False),
    ('infrastructure', 'सामुदायिक भवनको शौचालय बिग्रिएको', 'सामुदायिक भवनको शौचालयमा पानी र ढोका छैन, प्रयोग गर्न मिल्दैन।', 'CLOSED', 4, 'LOW', None, 75, True, True),
    ('road', 'खोला किनारको बाटोमा नाला नभएको', 'वर्षामा पानी बाटोमै जमेर बग्छ र बाटो बिग्रन्छ।', 'SUBMITTED', 5, 'MEDIUM', 12, 1, False, False),
    ('water', 'पानी ट्यांकी सफाइ भएको छैन', 'सामुदायिक ट्यांकी धेरै समयदेखि सफा गरिएको छैन; पानी धमिलो आउँछ।', 'SUBMITTED', 0, 'HIGH', 35, 0, False, False),
    ('electricity', 'बिजुलीको पोल कुहिएको', 'बाटोछेउको बिजुलीको पोल तल्तिर कुहिएको जस्तो देखिन्छ।', 'NEEDS_INFO', 3, 'HIGH', None, 3, False, False),
    ('other', 'सामग्री समीक्षामा अस्वीकृत (नमुना)', 'यो व्यक्तिगत आक्षेप भएकाले सार्वजनिक गर्न मिलेन भन्ने नमुना उदाहरण हो।', 'REJECTED', 2, 'LOW', None, 20, False, False),
]

RESPONSE_TEXT = {
    'ACKNOWLEDGED': ('समस्या हेरिएको छ र सम्बन्धित शाखासँग समन्वय गरिँदैछ।', 'सर्वप्रथम स्थलगत निरीक्षण, त्यसपछि आवश्यक बजेट र सामग्रीको व्यवस्था।', '२ हप्ताभित्र'),
    'IN_PROGRESS': ('काम सुरु गरिएको छ। प्रगति अपडेट यहीँ राखिनेछ।', 'मर्मत/निर्माण कार्य क्रमशः अघि बढाउने।', '१ महिनाभित्र'),
    'RESOLVED': ('काम सम्पन्न भएको छ। रिपोर्टरलाई पुष्टि गर्न अनुरोध छ।', 'मर्मत सम्पन्न, अन्तिम निरीक्षण भएको।', 'सम्पन्न'),
    'CLOSED': ('काम सम्पन्न र रिपोर्टरले पुष्टि गरेको छ।', 'मर्मत सम्पन्न।', 'सम्पन्न'),
}

FLOW = {
    'SUBMITTED': ['SUBMITTED'],
    'NEEDS_INFO': ['SUBMITTED', 'NEEDS_INFO'],
    'REJECTED': ['SUBMITTED', 'REJECTED'],
    'VERIFIED': ['SUBMITTED', 'VERIFIED'],
    'ACKNOWLEDGED': ['SUBMITTED', 'VERIFIED', 'ACKNOWLEDGED'],
    'IN_PROGRESS': ['SUBMITTED', 'VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS'],
    'RESOLVED': ['SUBMITTED', 'VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'RESOLVED'],
    'CLOSED': ['SUBMITTED', 'VERIFIED', 'ACKNOWLEDGED', 'IN_PROGRESS', 'RESOLVED', 'CLOSED'],
}


def _font(size):
    for path in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def placeholder_image(color, mood, seed):
    """Simple illustrative scene: 'before' is worn and muted, 'after' is clean and bright. Labelled DEMO."""
    rnd = random.Random(seed)
    w, h = 1200, 800
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    top, bottom = ((214, 222, 236), (240, 233, 222)) if mood == 'before' else ((170, 205, 245), (238, 244, 252))
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    hill = (108, 122, 96) if mood == 'before' else (74, 150, 96)
    hill2 = (86, 98, 78) if mood == 'before' else (48, 118, 78)
    d.polygon([(0, 470), (250, 350), (520, 450), (820, 330), (1200, 460), (1200, 800), (0, 800)], fill=hill)
    d.polygon([(0, 560), (330, 470), (700, 540), (1000, 470), (1200, 540), (1200, 800), (0, 800)], fill=hill2)
    road = (128, 122, 116) if mood == 'before' else (92, 96, 108)
    d.polygon([(470, 800), (730, 800), (640, 520), (590, 520)], fill=road)
    for i in range(5):
        y0 = 800 - i * 60
        d.polygon([(596 + i * 2, y0 - 20 - i * 6), (604 + i * 2, y0 - 20 - i * 6), (604 + i * 2, y0 - 44 - i * 6), (596 + i * 2, y0 - 44 - i * 6)], fill=(250, 210, 110))
    if mood == 'before':
        for _ in range(4):
            x, y = rnd.randint(520, 660), rnd.randint(620, 780)
            d.ellipse([x, y, x + rnd.randint(40, 80), y + rnd.randint(16, 30)], fill=(58, 54, 50))
        for _ in range(6):
            x, y = rnd.randint(500, 700), rnd.randint(600, 790)
            d.line([(x, y), (x + rnd.randint(-50, 50), y + rnd.randint(10, 40))], fill=(70, 66, 62), width=3)
    else:
        d.ellipse([950, 90, 1070, 210], fill=(255, 214, 102))
    d.rectangle([0, 0, 18, h], fill=color)
    label = 'BEFORE' if mood == 'before' else 'AFTER'
    d.rounded_rectangle([40, 40, 40 + 210, 100], radius=30, fill=(20, 26, 60))
    d.text((70, 52), label, font=_font(34), fill=(255, 255, 255))
    d.text((40, h - 64), 'DEMO IMAGE - not a real photo', font=_font(28), fill=(255, 255, 255))
    buf = BytesIO()
    img.save(buf, 'JPEG', quality=86)
    return ContentFile(buf.getvalue(), name=f'demo-{mood}-{seed}.jpg')


class Command(BaseCommand):
    help = 'Seed categories, toles, FAQs and labelled demo data.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete existing demo issues before seeding.')
        parser.add_argument('--no-demo', action='store_true', help='Only load categories, toles and FAQs.')

    @transaction.atomic
    def handle(self, *args, **opts):
        cats = self.seed_categories()
        from candidate.defaults import ensure_default
        ensure_default()
        toles = self.seed_toles()
        self.seed_faqs()
        from django.core.management import call_command
        call_command('seed_civic', no_demo=opts['no_demo'], reset=opts['reset'], stdout=self.stdout)
        if opts['no_demo']:
            self.stdout.write(self.style.SUCCESS('Categories, toles and FAQs are ready.'))
            return
        if opts['reset']:
            n, _ = Issue.objects.filter(is_demo=True).delete()
            self.stdout.write(f'Removed {n} old demo objects.')
        if Issue.objects.filter(is_demo=True).exists():
            self.stdout.write(self.style.WARNING('Demo issues already exist. Use --reset to recreate them.'))
        else:
            users = self.seed_users()
            self.seed_issues(cats, toles, users)
        self.stdout.write(self.style.SUCCESS('Done.'))
        self.stdout.write('\nDemo logins (development only, change or delete before going live):')
        self.stdout.write('  moderator / moderator123   -> /staff/ (review queue)')
        self.stdout.write('  rep_demo  / rep12345       -> /representative/dashboard/')
        self.stdout.write('  citizen   / citizen123     -> /dashboard/')
        self.stdout.write('Create a full admin with: python3 manage.py createsuperuser')

    def seed_categories(self):
        result = {}
        for order, (slug, ne, en, icon, color) in enumerate(CATEGORIES):
            obj, _ = Category.objects.update_or_create(
                slug=slug, defaults={'name_ne': ne, 'name_en': en, 'icon': icon, 'color': color, 'order': order})
            result[slug] = obj
        return result

    def seed_toles(self):
        d = settings.WARD_DEFAULTS
        toles = []
        for ne, en in TOLES:
            obj, _ = Tole.objects.get_or_create(name_ne=ne, ward=d['ward'], defaults={'name_en': en})
            toles.append(obj)
        # move anything filed under the old placeholder toles to real ones, then remove the placeholders
        for i, old in enumerate(Tole.objects.filter(name_ne__in=OLD_PLACEHOLDER_TOLES)):
            Issue.objects.filter(tole=old).update(tole=toles[i % len(toles)])
            old.delete()
        return toles

    def seed_faqs(self):
        # Matched by the English question so re-running adds new entries and refreshes these starter answers.
        for i, (qn, qe, an, ae) in enumerate(FAQS):
            FAQ.objects.update_or_create(question_en=qe, defaults={'question_ne': qn, 'answer_ne': an,
                                                                    'answer_en': ae, 'order': i})

    def seed_users(self):
        def make(username, password, **extra):
            user, created = User.objects.get_or_create(username=username, defaults=extra)
            if created:
                user.set_password(password)
                user.save()
            return user
        moderator = make('moderator', 'moderator123', first_name='नमुना समीक्षक', is_staff=True,
                         email='moderator@example.com')
        rep_user = make('rep_demo', 'rep12345', first_name='नमुना प्रतिनिधि', email='rep@example.com')
        citizen = make('citizen', 'citizen123', first_name='नमुना नागरिक', email='citizen@example.com')
        citizen.profile.phone = '9800000000'
        citizen.profile.save()
        rep, _ = Representative.objects.get_or_create(user=rep_user, defaults={
            'name': 'नमुना प्रतिनिधि (डेमो)', 'position': 'वडा प्रतिनिधि (नमुना)',
            'organization': 'वडा कार्यालय (नमुना)', 'verified': True,
            'bio': 'यो डेमो प्रतिनिधि खाता हो। वास्तविक प्रतिनिधि प्रमाणित भएपछि यसलाई हटाउनुहोस्।'})
        return {'moderator': moderator, 'citizen': citizen, 'rep': rep}

    def seed_issues(self, cats, toles, users):
        d = settings.WARD_DEFAULTS
        now = timezone.now()
        rnd = random.Random(4)
        for idx, (slug, title, desc, status, tole_i, prio, households, days_ago, pair, own) in enumerate(DEMO_ISSUES):
            tole = toles[tole_i]
            created = now - timedelta(days=days_ago, hours=rnd.randint(0, 10))
            issue = Issue.objects.create(
                title=title, description=desc, category=cats[slug], priority=prio, status=status,
                province=d['province'], district=d['district'], municipality=d['municipality'], ward=d['ward'],
                tole=tole, address='', households_affected=households,
                latitude=(tole.latitude or settings.WARD_DEFAULTS['lat'] + DEMO_SPREAD[tole_i % len(DEMO_SPREAD)][0]) + rnd.uniform(-0.003, 0.003),
                longitude=(tole.longitude or settings.WARD_DEFAULTS['lng'] + DEMO_SPREAD[tole_i % len(DEMO_SPREAD)][1]) + rnd.uniform(-0.003, 0.003),
                reporter=users['citizen'] if own else None, reporter_name='नमुना नागरिक', reporter_phone='9800000000',
                reporter_email='citizen@example.com' if own else '', is_anonymous=idx % 4 == 1, is_demo=True)
            color = cats[slug].color
            if pair:
                save_media(issue, placeholder_image(color, 'before', idx), 'IMAGE', IssueMedia.Stage.BEFORE, is_demo=True)
                save_media(issue, placeholder_image(color, 'after', idx), 'IMAGE', IssueMedia.Stage.AFTER, is_demo=True)
            else:
                save_media(issue, placeholder_image(color, 'before', idx), 'IMAGE', IssueMedia.Stage.EVIDENCE, is_demo=True)

            steps = FLOW[status]
            times = [created + timedelta(days=(days_ago * i) / (len(steps) * 1.6)) for i in range(len(steps))]
            verified_at = resolved_at = closed_at = None
            for step, when in zip(steps, times):
                ne, en, text_ne, text_en = STATUS_TEXT[Status(step)]
                note = ''
                if step == 'NEEDS_INFO':
                    note = 'कृपया पोलको फोटो र ठ्याक्कै स्थान थप्नुहोस्।'
                if step == 'REJECTED':
                    note = 'व्यक्तिगत आक्षेप भएकाले यो सार्वजनिक गर्न मिलेन।'
                IssueUpdate.objects.create(
                    issue=issue, title=ne, title_en=en, description=note, status=step, created_at=when,
                    is_public=step not in ('NEEDS_INFO', 'REJECTED'),
                    kind=IssueUpdate.Kind.RESPONSE if step == 'ACKNOWLEDGED' else IssueUpdate.Kind.STATUS,
                    created_by=users['rep'].user if step == 'ACKNOWLEDGED' else (users['moderator'] if step == 'VERIFIED' else None))
                if step == 'VERIFIED':
                    verified_at = when
                if step == 'RESOLVED':
                    resolved_at = when
                if step == 'CLOSED':
                    closed_at = when
            if status in RESPONSE_TEXT:
                resp, action, timeline = RESPONSE_TEXT[status]
                RepresentativeResponse.objects.create(issue=issue, representative=users['rep'], response=resp,
                                                      proposed_action=action, expected_timeline=timeline)
            Issue.objects.filter(pk=issue.pk).update(
                created_at=created, updated_at=times[-1], is_verified=status not in ('SUBMITTED', 'NEEDS_INFO', 'REJECTED'),
                verified_at=verified_at, resolved_at=resolved_at, closed_at=closed_at)
        self.stdout.write(f'Created {len(DEMO_ISSUES)} demo issues.')
