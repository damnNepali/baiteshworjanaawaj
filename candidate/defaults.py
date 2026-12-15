"""Starter profile text (Nepali + English). Written from the facts supplied by the campaign.
Everything here is editable in the admin (Candidate, Highlights, Milestones); verify each claim before publishing."""
from .models import Candidate, Highlight, Milestone

PROFILE = dict(
    name_ne='बिनोद कुमार दाहाल', name_en='Binod Kumar Dahal',
    position_ne='सभापति, राष्ट्रिय स्वतन्त्र पार्टी, बैतेश्वर–४',
    position_en='Chairperson, Rastriya Swatantra Party, Baiteshwor-4',
    party_ne='राष्ट्रिय स्वतन्त्र पार्टी', party_en='Rastriya Swatantra Party',
    tagline_ne='संघर्षबाट सिकेको अनुभव, बैतेश्वरको उज्यालो भविष्यको सोच',
    tagline_en='Experience earned through struggle, a vision for a brighter Baiteshwor',
    intro_ne=('अत्यन्त गरिब परिवारमा जन्मिएका बिनोद कुमार दाहालले घाँस–दाउरा गर्दै, समाजका सुखदुःखमा आत्मैदेखि साथ दिँदै '
              'आफ्नो स्तरअनुसार शिक्षा आर्जन गर्नुभयो। आज उहाँ प्रविधिमार्फत ७,००० भन्दा बढीको सीप बढाउने काममा लाग्नुभएको छ '
              'र बैतेश्वर–४ लाई आईटी हब बनाउने सपना बोकेर समुदायमाझ हुनुहुन्छ।'),
    intro_en=('Born into a very poor family, Binod Kumar Dahal cut grass and gathered firewood as a child, stood with his '
              'community in its joys and sorrows, and studied as far as his means allowed. Today he is helping more than '
              '7,000 people build skills through technology, and he carries a dream of making Baiteshwor-4 an IT hub.'),
    vision_ne=('बैतेश्वर–४ लाई आईटी हब बनाउने र विकासले हराभरा बनाउने सोच।\n\n'
               'तपाईंले दिनुभएका समस्या आफ्नो तहबाट समाधान गर्ने र सम्बन्धित निकायमा आवाज उठाउने काम गर्ने; '
               'समग्र बैतेश्वरको आवाज सम्बन्धित निकायसम्म पुर्‍याउने प्रतिबद्धता।\n\n'
               'विकास छिटो र पारदर्शी होस् भन्ने उद्देश्यले यो साइट सुरु गरिएको हो। आफ्नो नजिक देखिने जुनसुकै समस्या यहाँ शेयर गर्नुहोस्।'),
    vision_en=('A vision of making Baiteshwor-4 an IT hub and a greener, more developed place.\n\n'
               'A commitment to solve the problems you share at his own level, to raise them with the concerned agencies, '
               'and to carry the voice of all of Baiteshwor to those bodies.\n\n'
               'This site was launched so that development can be faster and more transparent. Share any problem you see near you.'),
)

HIGHLIGHTS = [
    ('७,०००+', '7,000+', 'कम्प्युटर र प्रविधि सिकेका व्यक्ति', 'People trained in computers & technology'),
    ('१९ वर्ष', '19 yrs', 'सजिलो कम्प्युटर सेन्टरको निरन्तर सञ्चालन', 'Of running Sajilo Computer Center'),
    ('७ वर्ष', '7 yrs', 'विदेश (दुबई) मा बसेर कमाएको अनुभव', 'Of work experience abroad (Dubai)'),
    ('२', '2', 'शाखा: मैनापोखरी र चारिकोट', 'Centres: Mainapokhari and Charikot'),
]

MILESTONES = [
    ('बाल्यकाल', 'Early life', 'अत्यन्त गरिब परिवारमा जन्म', 'Born into a very poor family', 'ti-home-heart',
     'घाँस–दाउरा गर्दै हुर्किएका उहाँले समाजका सुखदुःखमा आत्मैदेखि साथ दिँदै आफ्नो स्तरअनुसार शिक्षा आर्जन गर्नुभयो।',
     'He grew up cutting grass and collecting firewood, stood with his community in good times and bad, and studied as far as his means allowed.'),
    ('विदेश', 'Abroad', 'दुबईमा ७ वर्ष', 'Seven years in Dubai', 'ti-plane',
     'परिवारको गरिबीका कारण दुबई गएर ७ वर्ष बस्नुभयो। त्यहीँ नेपालमै केही गर्नुपर्छ भन्ने सोच बलियो बन्यो।',
     'Because of the family’s poverty he went to Dubai and stayed seven years. There, his determination to do something in Nepal grew stronger.'),
    ('सुरुवात', 'The start', 'सजिलो कम्प्युटर सेन्टर', 'Sajilo Computer Center', 'ti-device-desktop',
     'आफ्नो भाइसँग मिलेर ‘सजिलो कम्प्युटर सेन्टर’ नामक कम्पनी खडा गर्नुभयो, जसमार्फत ७,००० भन्दा बढीले कम्प्युटर र प्रविधि सिक्ने अवसर पाए।',
     'Together with his brother he founded the company ‘Sajilo Computer Center’, through which more than 7,000 people have learned computers and technology.'),
    ('विस्तार', 'Growth', 'CTEVT मान्यताप्राप्त प्रमाणपत्र', 'CTEVT-recognised certificates', 'ti-certificate',
     'सजिलो कम्प्युटर सेन्टर मैनापोखरी र चारिकोटमा सञ्चालनमा छ। CTEVT बाट मान्यताप्राप्त प्रमाणपत्रसहित कम्प्युटर र प्रविधिको शिक्षा दिइँदै आएको छ र विगत १९ वर्षदेखि निरन्तर सञ्चालनमा छ।',
     'Sajilo Computer Center operates in Mainapokhari and Charikot, teaching computers and technology with CTEVT-recognised certificates, and has been running continuously for 19 years.'),
    ('इन्टरनेट', 'Internet', 'बैतेश्वरमा इन्टरनेट र साइबर', 'Internet and cyber for Baiteshwor', 'ti-wifi',
     'नेपाल टेलिकमसँगको सहकार्य तथा कर्मचारीका रूपमा काम गर्दै इन्टरनेट जडान गर्दै आउनुभएको छ। उहाँ समग्र बैतेश्वरमा इन्टरनेट ल्याउने र कम्प्युटर साइबर खोल्ने पहिलो व्यक्ति हुनुहुन्छ।',
     'Working with Nepal Telecom, as a partner and as staff, he has been connecting people to the internet. He is the first person to bring internet to all of Baiteshwor and to open a computer cyber café there.'),
    ('आजको सोच', 'Today', 'गाउँको अनुभव, प्रविधिको दृष्टि', 'Village experience, a technology outlook', 'ti-bulb',
     'गाउँकै भूमिमा केही गर्ने अठोटका साथ आम जनता भएर दुःख भोगेकाले उहाँ यहाँको जनताको दुःख बुझ्नुहुन्छ, अवसर बुझ्नुहुन्छ र प्रविधिसँग परिचित हुनुहुन्छ। जीवनमा कसैलाई अहित नगरेको, सफा छविका व्यक्तिका रूपमा चिनिनुहुन्छ।',
     'Having lived the hardships of an ordinary villager and resolved to build something in his home soil, he understands the people’s struggles and opportunities and is at home with technology. He is known as a person with a clean image who has never harmed anyone.'),
]


def get_candidate():
    """The active candidate profile (created with starter text on first use), or None if switched off."""
    candidate = ensure_default()
    return candidate if candidate.is_active else None


def ensure_default():
    """Create the starter profile once (never overwrites edits made in the admin)."""
    candidate = Candidate.objects.first()
    if candidate:
        return candidate
    candidate = Candidate.objects.create(**PROFILE)
    for i, (nn, ne, ln, le) in enumerate(HIGHLIGHTS):
        Highlight.objects.create(candidate=candidate, number_ne=nn, number_en=ne, label_ne=ln, label_en=le, order=i)
    for i, (ll, le, tn, te, icon, xn, xe) in enumerate(MILESTONES):
        Milestone.objects.create(candidate=candidate, label_ne=ll, label_en=le, title_ne=tn, title_en=te,
                                 text_ne=xn, text_en=xe, icon=icon, order=i)
    return candidate
