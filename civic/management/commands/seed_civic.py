"""Starter content for the citizen-services pages.

    python3 manage.py seed_civic            # add anything missing
    python3 manage.py seed_civic --reset    # recreate the demo jobs, budget and ideas
    python3 manage.py seed_civic --no-demo  # only emergency numbers, training programmes and the hero video

* National short codes (100, 101, 102 ...) are added active.
* District and local offices are added INACTIVE with no number: fill in the real number in the admin
  (Citizen services → Emergency contacts), tick "active" and set "verified on".
* Jobs, budget figures and ideas are DEMO data (is_demo=True, shown with a "Demo" label).
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from civic.models import (BudgetSource, EmergencyContact, Expense, HeroVideo, Idea, JobPost, Project,
                          TrainingProgram)
from issues.models import Category

K = EmergencyContact.Kind

# (kind, name_ne, name_en, phone, is_24h)
NATIONAL = [
    (K.POLICE, 'नेपाल प्रहरी', 'Nepal Police', '100', True),
    (K.FIRE, 'दमकल', 'Fire brigade', '101', True),
    (K.AMBULANCE, 'एम्बुलेन्स', 'Ambulance', '102', True),
    (K.POLICE, 'ट्राफिक प्रहरी', 'Traffic police', '103', True),
    (K.HELPLINE, 'बाल हेल्पलाइन', 'Child helpline', '1098', True),
    (K.HELPLINE, 'महिला आयोग “खबर गरौँ”', 'Women’s commission helpline', '1145', True),
    (K.UTILITY, 'विद्युत प्राधिकरण (बत्ती गएको उजुरी)', 'NEA power-cut complaints', '1150', True),
]

# (kind, name_ne, name_en, person_ne, person_en, place_ne, place_en) — numbers to be filled in the admin
LOCAL = [
    (K.POLICE, 'जिल्ला प्रहरी कार्यालय, दोलखा', 'District Police Office, Dolakha', '', '', 'चरिकोट', 'Charikot'),
    (K.POLICE, 'नजिकको प्रहरी चौकी', 'Nearest police post', '', '', 'बैतेश्वर', 'Baiteshwor'),
    (K.HOSPITAL, 'जिल्ला अस्पताल, दोलखा', 'District hospital, Dolakha', '', '', 'चरिकोट', 'Charikot'),
    (K.HOSPITAL, 'जिरी अस्पताल', 'Jiri Hospital', '', '', 'जिरी', 'Jiri'),
    (K.HOSPITAL, 'वडाको स्वास्थ्य चौकी', 'Ward health post', '', '', 'बैतेश्वर–४', 'Baiteshwor-4'),
    (K.AMBULANCE, 'स्थानीय एम्बुलेन्स सेवा', 'Local ambulance service', '', '', 'बैतेश्वर', 'Baiteshwor'),
    (K.DISASTER, 'जिल्ला विपद् व्यवस्थापन समिति', 'District disaster management committee', '', '', 'चरिकोट', 'Charikot'),
    (K.OFFICE, 'जिल्ला प्रशासन कार्यालय, दोलखा', 'District Administration Office, Dolakha', 'प्रमुख जिल्ला अधिकारी', 'Chief District Officer', 'चरिकोट', 'Charikot'),
    (K.OFFICE, 'जिल्ला समन्वय समिति, दोलखा', 'District Coordination Committee, Dolakha', 'प्रमुख', 'Chief', 'चरिकोट', 'Charikot'),
    (K.OFFICE, 'बैतेश्वर गाउँपालिका कार्यालय', 'Baiteshwor Rural Municipality office', 'प्रमुख प्रशासकीय अधिकृत', 'Chief Administrative Officer', 'बैतेश्वर', 'Baiteshwor'),
    (K.OFFICE, 'बैतेश्वर–४ वडा कार्यालय', 'Baiteshwor-4 ward office', 'वडा सचिव', 'Ward secretary', 'बैतेश्वर–४', 'Baiteshwor-4'),
    (K.LEADER, 'बैतेश्वर गाउँपालिका', 'Baiteshwor Rural Municipality', 'अध्यक्ष', 'Chairperson', 'बैतेश्वर', 'Baiteshwor'),
    (K.LEADER, 'बैतेश्वर गाउँपालिका', 'Baiteshwor Rural Municipality', 'उपाध्यक्ष', 'Vice-chairperson', 'बैतेश्वर', 'Baiteshwor'),
    (K.LEADER, 'बैतेश्वर–४ वडा', 'Baiteshwor-4 ward', 'वडाध्यक्ष', 'Ward chairperson', 'बैतेश्वर–४', 'Baiteshwor-4'),
    (K.LEADER, 'भीमेश्वर नगरपालिका', 'Bhimeshwor Municipality', 'मेयर', 'Mayor', 'चरिकोट', 'Charikot'),
    (K.LEADER, 'जिरी नगरपालिका', 'Jiri Municipality', 'मेयर', 'Mayor', 'जिरी', 'Jiri'),
    (K.LEADER, 'कालिन्चोक गाउँपालिका', 'Kalinchok Rural Municipality', 'अध्यक्ष', 'Chairperson', 'कालिन्चोक', 'Kalinchok'),
    (K.LEADER, 'गौरीशंकर गाउँपालिका', 'Gaurishankar Rural Municipality', 'अध्यक्ष', 'Chairperson', 'गौरीशंकर', 'Gaurishankar'),
    (K.LEADER, 'तामाकोशी गाउँपालिका', 'Tamakoshi Rural Municipality', 'अध्यक्ष', 'Chairperson', 'तामाकोशी', 'Tamakoshi'),
    (K.LEADER, 'मेलुङ गाउँपालिका', 'Melung Rural Municipality', 'अध्यक्ष', 'Chairperson', 'मेलुङ', 'Melung'),
    (K.LEADER, 'बिगु गाउँपालिका', 'Bigu Rural Municipality', 'अध्यक्ष', 'Chairperson', 'बिगु', 'Bigu'),
    (K.LEADER, 'शैलुङ गाउँपालिका', 'Shailung Rural Municipality', 'अध्यक्ष', 'Chairperson', 'शैलुङ', 'Shailung'),
    (K.UTILITY, 'विद्युत प्राधिकरण वितरण केन्द्र, दोलखा', 'NEA distribution centre, Dolakha', '', '', 'चरिकोट', 'Charikot'),
    (K.UTILITY, 'खानेपानी उपभोक्ता समिति', 'Drinking water users’ committee', '', '', 'बैतेश्वर–४', 'Baiteshwor-4'),
]

T = TrainingProgram.Track
PLACEMENT_NE = 'तालिम पूरा गरी अन्तिम मूल्यांकन पास गर्नेलाई काम/इन्टर्नसिपमा जोड्ने ग्यारेन्टी'
PLACEMENT_EN = 'Guaranteed connection to work or an internship for everyone who completes the course and passes the final assessment'

TRAININGS = [
    (T.AI, 'AI प्रयोग: पढाइ र कामका लागि', 'Using AI for study and work',
     'ChatGPT, Claude जस्ता AI उपकरणबाट लेख्ने, अनुवाद गर्ने, डिजाइन बनाउने र काम छिटो सक्ने तरिका।',
     'Write, translate, design and work faster with AI tools such as ChatGPT and Claude.',
     'AI के हो र कसरी काम गर्छ\nराम्रो प्रश्न (prompt) लेख्ने तरिका\nनेपाली/अंग्रेजी लेखन र अनुवाद\nAI बाट तस्बिर र पोस्टर\nफ्रिल्यान्स काममा AI\nसुरक्षित र इमानदार प्रयोग',
     '६ हप्ता', '6 weeks'),
    (T.CONTENT, 'कन्टेन्ट क्रिएसन र सोसल मिडिया', 'Content creation & social media',
     'फेसबुक, युट्युब, टिकटकका लागि कन्टेन्ट योजना, सुटिङ, लेखन र पेज चलाउने सीप।',
     'Plan, shoot, write and run pages for Facebook, YouTube and TikTok.',
     'कन्टेन्ट योजना र क्यालेन्डर\nमोबाइलबाट सुटिङ\nक्याप्सन र थम्बनेल\nपेज/च्यानल व्यवस्थापन\nस्थानीय व्यवसायका लागि मार्केटिङ\nआम्दानीका बाटा',
     '८ हप्ता', '8 weeks'),
    (T.VIDEO, 'भिडियो सम्पादन', 'Video editing',
     'मोबाइल र कम्प्युटरमा भिडियो काट्ने, जोड्ने, क्याप्सन, संगीत र रङ मिलाउने व्यावहारिक तालिम।',
     'Hands-on cutting, captions, music and colour on phone and computer.',
     'CapCut र DaVinci Resolve परिचय\nकाट्ने, जोड्ने, ट्रान्जिसन\nक्याप्सन र टाइटल\nआवाज र संगीत\nरिल र सर्ट भिडियो\nग्राहकका लागि काम बुझाउने',
     '६ हप्ता', '6 weeks'),
    (T.PHOTO, 'फोटो सम्पादन र ग्राफिक डिजाइन', 'Photo editing & graphic design',
     'फोटो सफा गर्ने, रङ मिलाउने, पोस्टर, ब्यानर र सोसल मिडिया डिजाइन बनाउने।',
     'Retouch photos and design posters, banners and social posts.',
     'Lightroom/Snapseed मा रङ\nब्याकग्राउन्ड हटाउने\nCanva र Photoshop आधार\nपोस्टर र ब्यानर\nलोगो र ब्रान्डिङ आधार',
     '५ हप्ता', '5 weeks'),
    (T.TECH, 'कम्प्युटर, वेबसाइट र प्राविधिक सीप', 'Computer, websites & tech skills',
     'कम्प्युटर आधार, अफिस, इन्टरनेट सुरक्षा, सानो वेबसाइट बनाउने र मोबाइल/कम्प्युटर मर्मतको आधार।',
     'Computer basics, office tools, online safety, simple websites and basic repair.',
     'कम्प्युटर र टाइपिङ\nWord, Excel, PowerPoint\nइमेल र अनलाइन सुरक्षा\nसानो वेबसाइट बनाउने\nमोबाइल/कम्प्युटर मर्मत आधार',
     '८ हप्ता', '8 weeks'),
    (T.NONTECH, 'ग्राहक सेवा, सञ्चार र कार्यालय काम', 'Customer service, communication & office work',
     'अन्तर्वार्ता तयारी, बायोडाटा, बोलचाल, ग्राहक सेवा, हिसाबकिताब र कार्यालय व्यवहार।',
     'Interview prep, CV writing, communication, customer service, bookkeeping and office manners.',
     'बायोडाटा र अन्तर्वार्ता\nबोलचाल र प्रस्तुति\nग्राहक सेवा र फोन व्यवहार\nसामान्य हिसाबकिताब\nकार्यालय अनुशासन',
     '४ हप्ता', '4 weeks'),
]


class Command(BaseCommand):
    help = 'Load emergency numbers, training programmes and demo jobs / budget / ideas.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete and recreate demo jobs, budget and ideas.')
        parser.add_argument('--no-demo', action='store_true', help='Skip demo jobs, budget and ideas.')

    @transaction.atomic
    def handle(self, *args, **opts):
        if not HeroVideo.objects.exists():
            HeroVideo.objects.create()
        self.seed_emergency()
        self.seed_training()
        if opts['no_demo']:
            self.stdout.write(self.style.SUCCESS('Emergency numbers and training programmes are ready.'))
            return
        if opts['reset']:
            JobPost.objects.filter(is_demo=True).delete()
            Project.objects.filter(is_demo=True).delete()
            BudgetSource.objects.filter(is_demo=True).delete()
            Idea.objects.filter(is_demo=True).delete()
        if JobPost.objects.filter(is_demo=True).exists():
            self.stdout.write(self.style.WARNING('Demo civic data already exists. Use --reset to recreate it.'))
        else:
            self.seed_jobs()
            self.seed_budget()
            self.seed_ideas()
        self.stdout.write(self.style.SUCCESS('Citizen services ready. Fill in local phone numbers in the admin.'))

    def seed_emergency(self):
        for order, (kind, ne, en, phone, h24) in enumerate(NATIONAL):
            EmergencyContact.objects.get_or_create(
                phone=phone, is_national=True,
                defaults={'kind': kind, 'name_ne': ne, 'name_en': en, 'is_24h': h24, 'order': order})
        for order, (kind, ne, en, pne, pen, plne, plen) in enumerate(LOCAL, start=100):
            EmergencyContact.objects.get_or_create(
                name_ne=ne, person_ne=pne, is_national=False,
                defaults={'kind': kind, 'name_en': en, 'person_en': pen, 'place_ne': plne, 'place_en': plen,
                          'order': order, 'is_active': False, 'hours_ne': 'कार्यालय समय'})

    def seed_training(self):
        for order, (track, tne, ten, sne, sen, syl, dne, den) in enumerate(TRAININGS):
            TrainingProgram.objects.get_or_create(
                track=track, title_ne=tne,
                defaults={'title_en': ten, 'summary_ne': sne, 'summary_en': sen, 'syllabus': syl,
                          'duration_ne': dne, 'duration_en': den,
                          'schedule_ne': 'बिहान ६–८ वा शनिबार (पढाइ नबिग्रने गरी)',
                          'schedule_en': '6–8 am or Saturdays (around school and college)',
                          'mode': TrainingProgram.Mode.HYBRID, 'venue': 'बैतेश्वर–४', 'seats': 25,
                          'starts_on': timezone.localdate() + timedelta(days=30),
                          'placement_note_ne': PLACEMENT_NE, 'placement_note_en': PLACEMENT_EN, 'order': order})

    def seed_jobs(self):
        today = timezone.localdate()
        J = JobPost.Kind
        rows = [
            (J.LOCAL, 'स्वास्थ्य स्वयंसेविका (२ जना)', 'Health volunteers (2)', 'बैतेश्वर–४ वडा कार्यालय', 2, 'नियमानुसार',
             'वडाको स्वास्थ्य चौकीमा सहयोग गर्ने स्वयंसेविका आवश्यक।', 'स्थानीय बासिन्दा\nकम्तीमा कक्षा १० उत्तीर्ण', 20),
            (J.PART_TIME, 'सोसल मिडिया सहायक (पार्ट टाइम)', 'Social media assistant (part-time)', 'स्थानीय होटल व्यवसायी', 1, 'रु. १२,००० मासिक',
             'होटलको फेसबुक पेजका लागि फोटो, भिडियो र पोस्ट तयार गर्ने। कलेज पढ्दै गरेकालाई प्राथमिकता।', 'स्मार्टफोन\nकन्टेन्ट क्रिएसन तालिम लिएको भए राम्रो', 15),
            (J.PROGRAM, 'प्रधानमन्त्री रोजगार कार्यक्रम: श्रमिक दर्ता', 'PM Employment Programme: worker registration', 'बैतेश्वर गाउँपालिका', 30, '',
             'बेरोजगार व्यक्तिहरूको नाम दर्ता। रोजगार सेवा केन्द्रमा परिचयपत्रसहित सम्पर्क गर्नुहोस्।', '१८–५९ वर्ष\nनागरिकता', 25),
        ]
        for kind, tne, ten, org, pos, salary, desc, req, days in rows:
            JobPost.objects.create(kind=kind, title_ne=tne, title_en=ten, organization=org, place='बैतेश्वर–४',
                                   positions=pos, salary=salary, description=desc, requirements=req,
                                   deadline=today + timedelta(days=days), is_demo=True,
                                   apply_mode=JobPost.Apply.IN_PERSON if kind == J.PROGRAM else JobPost.Apply.HERE,
                                   contact_info='वडा कार्यालय, बैतेश्वर–४' if kind != J.PART_TIME else '')

    def seed_budget(self):
        today = timezone.localdate()
        fy = '2082/83'
        L = BudgetSource.Level
        src = {
            'fed': BudgetSource.objects.create(fiscal_year=fy, level=L.FEDERAL, title_ne='वित्तीय समानीकरण अनुदान', title_en='Fiscal equalisation grant', amount=Decimal('4500000'), is_demo=True),
            'prov': BudgetSource.objects.create(fiscal_year=fy, level=L.PROVINCE, title_ne='प्रदेश विशेष अनुदान', title_en='Province special grant', amount=Decimal('2000000'), is_demo=True),
            'mun': BudgetSource.objects.create(fiscal_year=fy, level=L.MUNICIPAL, title_ne='गाउँपालिकाबाट वडालाई', title_en='From the rural municipality', amount=Decimal('3200000'), is_demo=True),
            'com': BudgetSource.objects.create(fiscal_year=fy, level=L.COMMUNITY, title_ne='उपभोक्ता जनसहभागिता', title_en='Community contribution', amount=Decimal('600000'), is_demo=True),
        }
        cats = {c.slug: c for c in Category.objects.all()}
        P, M = Project.Status, Project.Method
        rows = [
            ('सानी मझुवा–पोखरे सडक स्तरोन्नति', 'Sani Majuwa–Pokhare road upgrade', 'सानी मझुवा', 'road', 'fed', '3500000',
             M.TENDER, 'नमुना निर्माण सेवा प्रा.लि.', '3380000', -120, 40, None, P.IN_PROGRESS, 60,
             [(-100, 'मोबिलाइजेसन पेस्की', '700000'), (-50, 'पहिलो रनिङ बिल', '1200000')]),
            ('खानेपानी ट्याङ्की निर्माण', 'Drinking water tank', 'उन्यचौर', 'water', 'prov', '1800000',
             M.USER_COMMITTEE, 'उन्यचौर खानेपानी उपभोक्ता समिति', '1800000', -200, -20, None, P.IN_PROGRESS, 45,
             [(-180, 'सिमेन्ट र छड', '950000'), (-90, 'पाइप र फिटिङ', '780000')]),
            ('विद्यालय शौचालय', 'School toilets', 'हिटी', 'education', 'mun', '900000',
             M.QUOTATION, 'स्थानीय निर्माण सेवा', '860000', -260, -60, -40, P.HANDED_OVER, 100,
             [(-230, 'निर्माण सामग्री', '520000'), (-70, 'अन्तिम भुक्तानी', '340000')]),
            ('झोलुङ्गे पुल मर्मत', 'Suspension bridge repair', 'कुडार', 'bridge', 'mun', '1200000',
             M.TENDER, '', None, None, 90, None, P.TENDERING, 0, []),
        ]
        for tne, ten, place, cat, s, alloc, method, contractor, camount, agree, deadline, handover, status, prog, exps in rows:
            project = Project.objects.create(
                fiscal_year=fy, title_ne=tne, title_en=ten, place=place, sector=cats.get(cat), source=src[s],
                allocated_amount=Decimal(alloc), method=method, contractor=contractor,
                contract_amount=Decimal(camount) if camount else None,
                agreement_date=today + timedelta(days=agree) if agree is not None else None,
                deadline=today + timedelta(days=deadline), status=status, progress=prog,
                handover_date=today + timedelta(days=handover) if handover is not None else None, is_demo=True,
                description='नमुना (डेमो) विवरण। वास्तविक योजना थपेपछि यसलाई हटाउनुहोस्।')
            for days, desc, amount in exps:
                Expense.objects.create(project=project, date=today + timedelta(days=days), description=desc,
                                       paid_to=contractor, amount=Decimal(amount))

    def seed_ideas(self):
        I = Idea.Topic
        rows = [
            (I.YOUTH, 'वडामा निःशुल्क वाइफाइ र पढ्ने कोठा', 'वडा कार्यालय नजिकै विद्यार्थीले पढ्न र अनलाइन काम गर्न मिल्ने निःशुल्क वाइफाइसहितको कोठा बनाऔँ।', 'सुनिता', 'पोखरे', 24, Idea.Status.CONSIDERING),
            (I.AGRICULTURE, 'तरकारी संकलन केन्द्र', 'किसानले उत्पादन गरेको तरकारी एकै ठाउँमा जम्मा गरेर चरिकोट/काठमाडौं पठाउने व्यवस्था भए राम्रो मूल्य पाइन्छ।', '', 'देउराली', 17, Idea.Status.PUBLISHED),
            (I.TOURISM, 'ड्रोन भिडियोबाट पर्यटन प्रचार', 'बैतेश्वरका सुन्दर ठाउँको ड्रोन भिडियो र होमस्टेको जानकारी एउटै पेजमा राखौँ।', 'राजेश', '', 9, Idea.Status.PLANNED),
        ]
        for topic, title, body, name, tole, supporters, status in rows:
            Idea.objects.create(topic=topic, title=title, body=body, name=name, tole_text=tole,
                                supporters=supporters, status=status, is_demo=True)
